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

        tb = tier_breakdown[tier]
        tb["agents"].append(agent_id)
        tb["call_count"] += 1
        tb["input_tokens"] += inp
        tb["output_tokens"] += out
        tb["total_tokens"] += tok
        tb["weighted_token_units"] += weighted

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
        "efficiency_verdict": f"Tiết kiệm {round(savings_percent, 1)}% chi phí token nhờ Model Cost Routing",
    }


def print_telemetry_report(telemetry_data: dict[str, Any]) -> None:
    """Hiển thị bảng báo cáo Telemetry trực quan trên Console."""
    try:
        from rich.console import Console
        from rich.panel import Panel
        from rich.table import Table

        console = Console()
        has_rich = True
    except ImportError:
        console = None
        has_rich = False

    if has_rich and console:
        title = f"[bold green]📊 BÁO CÁO TELEMETRY & TỐI ƯU CHI PHÍ TOKEN ({telemetry_data['feature_slug']})[/bold green]"
        table = Table(title=title, show_lines=True)
        table.add_column("Tầng Model (Tier)", style="bold cyan")
        table.add_column("Hệ Số Giá", justify="center")
        table.add_column("Số Subagents", justify="center")
        table.add_column("Tổng Token Ước Tính", justify="right")
        table.add_column("Weighted Cost Units", justify="right", style="bold yellow")
        table.add_column("Danh Sách Subagents Phụ Trách", style="dim")

        for tier, data in telemetry_data["tier_breakdown"].items():
            if data["call_count"] == 0:
                continue
            table.add_row(
                tier.upper(),
                f"{data['cost_factor']}x",
                str(data["call_count"]),
                f"{data['total_tokens']:,}",
                f"{data['weighted_token_units']:,.1f}",
                ", ".join(data["agents"]),
            )

        console.print(table)
        summary_panel = f"""
[bold]Tổng Token Ước Tính[/bold]   : [cyan]{telemetry_data['total_tokens_estimated']:,}[/cyan] tokens (In: {telemetry_data['input_tokens_total']:,} | Out: {telemetry_data['output_tokens_total']:,})
[bold]Chi Phí Thực Tế (Weighted)[/bold]: [yellow]{telemetry_data['actual_weighted_cost_units']:,} units[/yellow]
[bold]Chi Phí Nếu Chạy 100% Pro[/bold]  : [red]{telemetry_data['baseline_all_pro_cost_units']:,} units[/red]
[bold green]💰 TỶ LỆ TIẾT KIỆM NGÂN SÁCH[/bold green]: [bold green]{telemetry_data['cost_savings_percent']}%[/bold green]
"""
        console.print(Panel(summary_panel, title="🎯 HIỆU SUẤT TỐI ƯU HÓA"))
    else:
        print("=" * 72)
        print(
            f"📊 BÁO CÁO TELEMETRY & TỐI ƯU CHI PHÍ TOKEN ({telemetry_data['feature_slug']})"
        )
        print("=" * 72)
        print(
            f"• Tổng token ước tính   : {telemetry_data['total_tokens_estimated']:,} tokens"
        )
        print(
            f"• Chi phí thực tế (Units): {telemetry_data['actual_weighted_cost_units']:,}"
        )
        print(
            f"• Chi phí nếu 100% Pro   : {telemetry_data['baseline_all_pro_cost_units']:,}"
        )
        print(
            f"• 💰 Tỷ lệ tiết kiệm     : {telemetry_data['cost_savings_percent']}%"
        )
        print("-" * 72)
        for tier, data in telemetry_data["tier_breakdown"].items():
            if data["call_count"] > 0:
                print(
                    f"  [{tier.upper():10}] {data['cost_factor']:4}x | {data['total_tokens']:6,} tokens | Agents: {', '.join(data['agents'])}"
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
    args = parser.parse_args()

    data = calculate_telemetry(args.slug)

    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print_telemetry_report(data)

    return 0


if __name__ == "__main__":
    sys.exit(main())
