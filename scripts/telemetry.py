#!/usr/bin/env python3
"""
telemetry.py — Giám Sát Chi Phí Token & Tối Ưu Hóa Ngân Sách AI (Token Telemetry & Cost Optimizer).
Thuộc hệ thống AI-Vibe-Coding (Antigravity 2.0).

Chức năng:
1. Đọc ma trận phân bổ model Single Source of Truth từ config/model_router.yaml.
2. Đo lường và ước tính lượng token tiêu thụ theo từng Subagent / Squad qua các giai đoạn SDLC:
   - Phân tầng mô hình (Pro: 5.0x, Flash: 1.0x, Flash-Lite: 0.25x, Inherit: 5.0x).
3. Tính toán Hệ số Tiết kiệm Chi phí (Cost Savings % vs All-Pro Baseline).
4. Tích hợp trực tiếp vào:
   - RELEASE_MANIFEST.json qua bundle_release.py.
   - Bảng điều khiển dòng lệnh vibe telemetry / vibe cost.
"""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

# Đảm bảo console UTF-8 trên Windows
if (
    hasattr(sys.stdout, "reconfigure")
    and sys.stdout.encoding
    and sys.stdout.encoding.lower() != "utf-8"
):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if (
    hasattr(sys.stderr, "reconfigure")
    and sys.stderr.encoding
    and sys.stderr.encoding.lower() != "utf-8"
):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
MODEL_ROUTER_FILE = ROOT_DIR / "config" / "model_router.yaml"


def load_model_router_config() -> dict[str, Any]:
    """Tải cấu hình phân tầng model từ config/model_router.yaml."""
    if not MODEL_ROUTER_FILE.exists():
        return {
            "tiers": {
                "pro": {"relative_cost_factor": 5.0},
                "flash": {"relative_cost_factor": 1.0},
                "flash_lite": {"relative_cost_factor": 0.25},
                "inherit": {"relative_cost_factor": 5.0},
            },
            "agents_allocation": {},
        }
    with open(MODEL_ROUTER_FILE, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


# Bảng ước lượng token trung bình cho từng vai trò trong quy trình SDLC chuẩn
STAGE_TOKEN_ESTIMATES: dict[str, dict[str, int]] = {
    "account-lead": {"input_tokens": 1200, "output_tokens": 800},
    "lead-ba": {"input_tokens": 3500, "output_tokens": 2500},
    "uiux-designer": {"input_tokens": 2500, "output_tokens": 1800},
    "system-architect": {"input_tokens": 4000, "output_tokens": 2800},
    "security-architect": {"input_tokens": 3000, "output_tokens": 2000},
    "tech-planner": {"input_tokens": 4500, "output_tokens": 3500},
    "db-dev": {"input_tokens": 3000, "output_tokens": 2200},
    "frontend-dev": {"input_tokens": 5000, "output_tokens": 4000},
    "backend-dev": {"input_tokens": 5500, "output_tokens": 4200},
    "devops-engineer": {"input_tokens": 2000, "output_tokens": 1200},
    "qa-tester": {"input_tokens": 4000, "output_tokens": 2000},
    "code-reviewer": {"input_tokens": 6000, "output_tokens": 3000},
    "release-engineer": {"input_tokens": 1500, "output_tokens": 1000},
    "tech-writer": {"input_tokens": 3000, "output_tokens": 2500},
    "handover-lead": {"input_tokens": 2000, "output_tokens": 1500},
}

SDLC_PHASES: dict[str, dict[str, Any]] = {
    "1. Discovery & Solutions": {
        "icon": "🔍",
        "agents": ["account-lead", "lead-ba", "uiux-designer"],
    },
    "2. Architecture & Planning": {
        "icon": "📐",
        "agents": ["system-architect", "security-architect", "tech-planner"],
    },
    "3. Core Engineering": {
        "icon": "⚡",
        "agents": ["db-dev", "frontend-dev", "backend-dev", "devops-engineer"],
    },
    "4. QA & Security Audit": {
        "icon": "🛡️",
        "agents": ["qa-tester", "code-reviewer"],
    },
    "5. Release & Handover": {
        "icon": "📦",
        "agents": ["release-engineer", "tech-writer", "handover-lead"],
    },
}


def render_ascii_bar(value: float, max_val: float, width: int = 25) -> str:
    """Tạo thanh biểu đồ ngang ASCII/Unicode trực quan."""
    if max_val <= 0:
        return "░" * width
    ratio = min(max(value / max_val, 0.0), 1.0)
    filled_len = int(round(ratio * width))
    return "█" * filled_len + "░" * (width - filled_len)


def calculate_telemetry(feature_slug: str | None = None) -> dict[str, Any]:
    """Tính toán chi tiết số liệu tiêu thụ token và hiệu suất chi phí."""
    router_cfg = load_model_router_config()
    tiers_cfg = router_cfg.get("tiers", {})
    allocations = router_cfg.get("agents_allocation", {})

    cost_factors = {
        "pro": float(tiers_cfg.get("pro", {}).get("relative_cost_factor", 5.0)),
        "flash": float(tiers_cfg.get("flash", {}).get("relative_cost_factor", 1.0)),
        "flash_lite": float(
            tiers_cfg.get("flash_lite", {}).get("relative_cost_factor", 0.25)
        ),
        "inherit": float(
            tiers_cfg.get("pro", {}).get("relative_cost_factor", 5.0)
        ),  # Inherit bám sát Pro
    }

    tier_breakdown: dict[str, dict[str, Any]] = {
        tier: {
            "agents": [],
            "call_count": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "cost_factor": factor,
            "weighted_token_units": 0.0,
        }
        for tier, factor in cost_factors.items()
    }

    total_input = 0
    total_output = 0
    total_tokens = 0
    actual_weighted_cost = 0.0
    baseline_all_pro_cost = 0.0

    agent_costs: dict[str, dict[str, Any]] = {}

    for agent_id, est in STAGE_TOKEN_ESTIMATES.items():
        agent_info = allocations.get(agent_id, {})
        tier = agent_info.get("tier", "inherit")
        if tier not in tier_breakdown:
            tier = "inherit"

        inp = est["input_tokens"]
        out = est["output_tokens"]
        tok = inp + out
        factor = cost_factors.get(tier, 1.0)
        weighted = tok * factor
        pro_baseline = tok * cost_factors["pro"]

        total_input += inp
        total_output += out
        total_tokens += tok
        actual_weighted_cost += weighted
        baseline_all_pro_cost += pro_baseline

        agent_costs[agent_id] = {
            "tier": tier,
            "tokens": tok,
            "weighted": weighted,
            "input": inp,
            "output": out,
        }

        tb = tier_breakdown[tier]
        tb["agents"].append(agent_id)
        tb["call_count"] += 1
        tb["input_tokens"] += inp
        tb["output_tokens"] += out
        tb["total_tokens"] += tok
        tb["weighted_token_units"] += weighted

    # Tính toán phân bổ theo 5 giai đoạn SDLC
    phase_breakdown: dict[str, dict[str, Any]] = {}
    for phase_name, p_data in SDLC_PHASES.items():
        p_tokens = sum(agent_costs.get(a, {}).get("tokens", 0) for a in p_data["agents"])
        p_weighted = sum(agent_costs.get(a, {}).get("weighted", 0.0) for a in p_data["agents"])
        p_share = (p_tokens / total_tokens * 100.0) if total_tokens > 0 else 0.0
        phase_breakdown[phase_name] = {
            "icon": p_data["icon"],
            "agents": p_data["agents"],
            "total_tokens": p_tokens,
            "weighted_units": round(p_weighted, 1),
            "share_percent": round(p_share, 1),
        }

    savings_percent = 0.0
    if baseline_all_pro_cost > 0:
        savings_percent = (
            (baseline_all_pro_cost - actual_weighted_cost) / baseline_all_pro_cost
        ) * 100.0

    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "feature_slug": feature_slug or "full_sdlc_lifecycle",
        "total_subagents_modeled": len(STAGE_TOKEN_ESTIMATES),
        "total_tokens_estimated": total_tokens,
        "input_tokens_total": total_input,
        "output_tokens_total": total_output,
        "actual_weighted_cost_units": round(actual_weighted_cost, 2),
        "baseline_all_pro_cost_units": round(baseline_all_pro_cost, 2),
        "cost_savings_percent": round(savings_percent, 1),
        "tier_breakdown": tier_breakdown,
        "phase_breakdown": phase_breakdown,
        "efficiency_verdict": f"Tiết kiệm {round(savings_percent, 1)}% chi phí token nhờ Model Cost Routing",
    }


def print_telemetry_report(
    telemetry_data: dict[str, Any], show_dashboard: bool = True
) -> None:
    """Hiển thị bảng báo cáo Telemetry trực quan trên Console với Biểu đồ Thanh ngang."""
    if not show_dashboard:
        return
    try:
        from rich.console import Console
        from rich.panel import Panel
        from rich.table import Table

        console = Console()
        has_rich = True
    except ImportError:
        console = None
        has_rich = False

    tot_tokens = telemetry_data["total_tokens_estimated"]
    baseline_cost = telemetry_data["baseline_all_pro_cost_units"]
    actual_cost = telemetry_data["actual_weighted_cost_units"]
    savings = telemetry_data["cost_savings_percent"]

    if has_rich and console:
        title = f"[bold green]📊 BÁO CÁO TELEMETRY & TỐI ƯU CHI PHÍ TOKEN ({telemetry_data['feature_slug']})[/bold green]"
        table = Table(title=title, show_lines=True)
        table.add_column("Tầng Model (Tier)", style="bold cyan")
        table.add_column("Hệ Số Giá", justify="center")
        table.add_column("Số Subagents", justify="center")
        table.add_column("Tổng Token", justify="right")
        table.add_column("Biểu Đồ Phân Bổ", justify="left")
        table.add_column("Weighted Cost Units", justify="right", style="bold yellow")
        table.add_column("Danh Sách Subagents Phụ Trách", style="dim")

        for tier, data in telemetry_data["tier_breakdown"].items():
            if data["call_count"] == 0:
                continue
            ratio = (data["total_tokens"] / tot_tokens) if tot_tokens > 0 else 0
            bar = render_ascii_bar(data["total_tokens"], tot_tokens, width=16)
            table.add_row(
                tier.upper(),
                f"{data['cost_factor']}x",
                str(data["call_count"]),
                f"{data['total_tokens']:,}",
                f"{bar} {ratio*100:.1f}%",
                f"{data['weighted_token_units']:,.1f}",
                ", ".join(data["agents"]),
            )

        console.print(table)

        # Bảng 5 Giai đoạn SDLC
        if "phase_breakdown" in telemetry_data:
            phase_table = Table(
                title="[bold cyan]🏛️ MA TRẬN TIÊU THỤ TOKEN THEO 5 GIAI ĐOẠN SDLC[/bold cyan]",
                show_lines=True,
            )
            phase_table.add_column("Giai đoạn SDLC", style="bold")
            phase_table.add_column("Tác tử đảm trách", style="dim")
            phase_table.add_column("Tổng Token", justify="right")
            phase_table.add_column("Tỷ Trọng (%)", justify="left")
            phase_table.add_column("Weighted Units", justify="right", style="yellow")

            for p_name, p_data in telemetry_data["phase_breakdown"].items():
                p_bar = render_ascii_bar(p_data["total_tokens"], tot_tokens, width=14)
                phase_table.add_row(
                    f"{p_data['icon']} {p_name}",
                    ", ".join(p_data["agents"]),
                    f"{p_data['total_tokens']:,}",
                    f"{p_bar} {p_data['share_percent']}%",
                    f"{p_data['weighted_units']:,}",
                )
            console.print(phase_table)

        # Biểu đồ so sánh chi phí tiết kiệm
        bar_baseline = render_ascii_bar(baseline_cost, baseline_cost, width=28)
        bar_actual = render_ascii_bar(actual_cost, baseline_cost, width=28)

        summary_panel = f"""
[bold]Tổng Token Ước Tính[/bold]   : [cyan]{tot_tokens:,}[/cyan] tokens (In: {telemetry_data['input_tokens_total']:,} | Out: {telemetry_data['output_tokens_total']:,})

[bold red]BASELINE (100% Pro)[/bold red]  : {bar_baseline} [red]{baseline_cost:,.0f} units (100.0%)[/red]
[bold green]ACTUAL ROUTED[/bold green]        : {bar_actual} [green]{actual_cost:,.0f} units ({actual_cost/baseline_cost*100:.1f}%)[/green]

[bold green]💰 TỶ LỆ TIẾT KIỆM RÒNG[/bold green] : [bold green]{savings}%[/bold green] (-{baseline_cost - actual_cost:,.0f} cost units)
[dim]👉 Tiết kiệm ngân sách gấp {baseline_cost / actual_cost:.1f}x so với việc triển khai toàn bộ tác tử trên model Pro.[/dim]
"""
        console.print(Panel(summary_panel, title="🎯 HIỆU SUẤT TỐI ƯU HÓA CHI PHÍ TOKEN"))
    else:
        print("=" * 72)
        print(
            f"📊 BÁO CÁO TELEMETRY & TỐI ƯU CHI PHÍ TOKEN ({telemetry_data['feature_slug']})"
        )
        print("=" * 72)
        print(f"• Tổng token ước tính   : {tot_tokens:,} tokens")
        print(f"• Chi phí thực tế (Units): {actual_cost:,}")
        print(f"• Chi phí nếu 100% Pro   : {baseline_cost:,}")
        print(f"• 💰 Tỷ lệ tiết kiệm     : {savings}%")
        print("-" * 72)
        for tier, data in telemetry_data["tier_breakdown"].items():
            if data["call_count"] > 0:
                bar = render_ascii_bar(data["total_tokens"], tot_tokens, width=15)
                ratio = (data["total_tokens"] / tot_tokens * 100) if tot_tokens > 0 else 0
                print(
                    f"  [{tier.upper():10}] {bar} {ratio:5.1f}% | {data['total_tokens']:6,} tokens | Agents: {', '.join(data['agents'])}"
                )
        print("=" * 72)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="AI-Vibe-Coding Token Telemetry & Cost Optimization"
    )
    parser.add_argument("--slug", default=None, help="Feature slug tùy chọn")
    parser.add_argument(
        "--json", action="store_true", help="Xuất kết quả định dạng JSON"
    )
    parser.add_argument(
        "--dashboard",
        action="store_true",
        help="Hiển thị bảng điều khiển Telemetry trực quan",
    )
    args = parser.parse_args()

    data = calculate_telemetry(args.slug)

    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print_telemetry_report(data, show_dashboard=args.dashboard)

    return 0


if __name__ == "__main__":
    sys.exit(main())
