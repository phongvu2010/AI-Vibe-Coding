from pathlib import Path

import yaml

BASE_DIR = Path(__file__).resolve().parent.parent


def test_company_profile_exists_and_valid():
    """Kiểm tra tính hợp lệ của cấu hình company_profile.yaml."""
    cfg_file = BASE_DIR / "config" / "company_profile.yaml"
    assert cfg_file.exists(), "config/company_profile.yaml không tồn tại!"
    data = yaml.safe_load(cfg_file.read_text(encoding="utf-8"))
    assert "company" in data
    assert "engineering_standards" in data
    assert "guardrails" in data


def test_model_router_tiers():
    """Kiểm tra ma trận model_router.yaml phân bổ đúng tiers."""
    cfg_file = BASE_DIR / "config" / "model_router.yaml"
    assert cfg_file.exists(), "config/model_router.yaml không tồn tại!"
    data = yaml.safe_load(cfg_file.read_text(encoding="utf-8"))
    assert "agents_allocation" in data
    routing = data["agents_allocation"]
    # Kiểm tra các role then chốt
    assert "lead-ba" in routing
    assert "system-architect" in routing
    assert "qa-tester" in routing
    assert "code-reviewer" in routing


def test_spec_templates_exist():
    """Kiểm tra sự hiện diện của 4 spec templates chuẩn."""
    templates_dir = BASE_DIR / "templates" / "specs"
    assert templates_dir.exists(), "templates/specs không tồn tại!"
    expected_templates = [
        "prd-template.md",
        "plan-template.md",
        "test-report-template.md",
        "review-report-template.md",
    ]
    for tmpl in expected_templates:
        assert (templates_dir / tmpl).exists(), f"Thiếu template: {tmpl}"


def test_all_registered_subagents_have_spec_files():
    """Kiểm tra toàn bộ 15 subagents và squads đều có file định nghĩa markdown."""
    agents_dir = BASE_DIR / ".agent" / "agents"
    assert agents_dir.exists()

    required_agents = [
        "account-lead.md",
        "lead-ba.md",
        "uiux-designer.md",
        "system-architect.md",
        "security-architect.md",
        "tech-planner.md",
        "db-dev.md",
        "frontend-dev.md",
        "backend-dev.md",
        "devops-engineer.md",
        "qa-tester.md",
        "code-reviewer.md",
        "release-engineer.md",
        "tech-writer.md",
        "handover-lead.md",
        "fast-track-squad.md",
    ]
    for agent_file in required_agents:
        assert (agents_dir / agent_file).exists(), f"Thiếu file agent: {agent_file}"


def test_skills_catalog():
    """Kiểm tra các skills cốt lõi đều hiện diện đầy đủ."""
    skills_dir = BASE_DIR / ".agent" / "skills"
    assert skills_dir.exists()

    required_skills = [
        "requirement_elicitation",
        "gherkin_generator",
        "threat_modeling_stride",
        "contract_synchronizer",
        "db_sqlalchemy_alembic",
        "backend_fastapi_clean",
        "frontend_nextjs_tailwind",
        "frontend-vite",
        "mobile_react_native_expo",
        "ui-ux-pro-max",
        "test_runner_suite",
        "code_review_evaluator",
        "secret_scanner",
        "release_packager",
        "uat_checklist_builder",
    ]
    for skill in required_skills:
        assert (
            skills_dir / skill / "SKILL.md"
        ).exists(), f"Thiếu SKILL.md tại: {skill}"


def test_tech_lead_profile_exists():
    """Kiểm tra sự hiện diện của tech_lead_profile.yaml."""
    profile = BASE_DIR / "config" / "tech_lead_profile.yaml"
    assert profile.exists(), "config/tech_lead_profile.yaml không tồn tại!"
    data = yaml.safe_load(profile.read_text(encoding="utf-8"))
    assert "tech_lead" in data
    assert "familiar_stacks" in data["tech_lead"]


def test_scoped_agents_md_rules():
    """Kiểm tra các quy tắc AGENTS.md phân tầng theo thư mục src/*/."""
    layers = ["backend", "frontend", "mobile", "db"]
    for layer in layers:
        rule_file = BASE_DIR / "src" / layer / "AGENTS.md"
        assert rule_file.exists(), f"Thiếu scoped rule file: src/{layer}/AGENTS.md"


def test_subteams_definition_files():
    """Kiểm tra .agent/subteams/ đã được sunset và 6 squads chuẩn nằm tại .agent/agents/."""
    subteams_dir = BASE_DIR / ".agent" / "subteams"
    assert (
        not subteams_dir.exists()
    ), ".agent/subteams/ deprecated phải được gỡ bỏ (SSOT là .agent/agents/)"
    agents_dir = BASE_DIR / ".agent" / "agents"
    expected_squads = [
        "discovery-squad.md",
        "architecture-squad.md",
        "dev-squad.md",
        "qa-squad.md",
        "release-squad.md",
        "fast-track-squad.md",
    ]
    for squad in expected_squads:
        assert (agents_dir / squad).exists(), f"Thiếu canonical squad: {squad}"


def test_playbook_and_e2e_suite_exist():
    """Kiểm tra docs/company/PLAYBOOK.md và Frontend headless E2E suite."""
    assert (
        BASE_DIR / "docs" / "company" / "PLAYBOOK.md"
    ).exists(), "Thiếu docs/company/PLAYBOOK.md!"
    assert (
        BASE_DIR / "src" / "frontend" / "scripts" / "run_e2e_tests.cjs"
    ).exists(), "Thiếu run_e2e_tests.cjs!"


def test_subteam_aliases_exist():
    """Kiểm tra sự hiện diện của các file Squad Orchestrators chuẩn hóa."""
    agents_dir = BASE_DIR / ".agent" / "agents"
    expected_squads = [
        "discovery-squad.md",
        "architecture-squad.md",
        "dev-squad.md",
        "qa-squad.md",
        "release-squad.md",
        "fast-track-squad.md",
    ]
    for squad in expected_squads:
        assert (agents_dir / squad).exists(), f"Thiếu squad orchestrator file: {squad}"


def test_universal_api_client_capabilities():
    """Kiểm tra tính năng của Universal Typed API Client trong frontend."""
    client_file = BASE_DIR / "src" / "frontend" / "src" / "lib" / "api" / "client.ts"
    assert client_file.exists(), "src/frontend/src/lib/api/client.ts không tồn tại!"
    content = client_file.read_text(encoding="utf-8")
    assert "getApiBaseUrl" in content
    assert "apiRequest" in content
    assert "apiClient" in content
    assert "clearClientApiCache" in content
    assert "checkApiHealth" in content


def test_auto_healing_prompt_generation():
    """Kiểm tra hàm sinh prompt Auto-Healing cho Dev trong parse_traceback.py."""
    from scripts.parse_traceback import format_fix_prompt_for_dev

    mock_defect = {
        "file_path": "src/backend/app/api/v1/users.py",
        "line": 15,
        "test_name": "test_get_user_not_found",
        "error_message": "AssertionError: 404 != 200",
    }
    prompt = format_fix_prompt_for_dev(mock_defect)
    assert "MICRO-PATCH GUARDRAILS" in prompt
    assert "src/backend/app/api/v1/users.py" in prompt


def test_gate_review_script_exists():
    """Kiểm tra sự hiện diện của generate_gate_review.py."""
    assert (
        BASE_DIR / "scripts" / "generate_gate_review.py"
    ).exists(), "Thiếu generate_gate_review.py!"


def test_makefile_extended_targets():
    """Kiểm tra các targets cốt lõi và aliases trong Lean Makefile."""
    makefile_content = (BASE_DIR / "Makefile").read_text(encoding="utf-8")
    expected_targets = [
        "subteams:",
        "docker-build:",
        "gate-interactive:",
        "check-contracts:",
        "check-migrations:",
        "setup-nextjs:",
        "setup-vite:",
        "setup-mobile:",
        "ci:",
    ]
    for target in expected_targets:
        assert target in makefile_content, f"Thiếu target trong Makefile: {target}"


def test_secret_scanner_skill_patterns():
    """Kiểm tra Secret Scanner 7 regex patterns trong SKILL.md."""
    secret_skill_content = (
        BASE_DIR / ".agent" / "skills" / "secret_scanner" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "OpenAI / Anthropic Keys" in secret_skill_content
    assert "Google API Keys" in secret_skill_content
    assert "GitHub Personal Tokens" in secret_skill_content
    assert "Private Keys & Certificates" in secret_skill_content
    assert "[CRITICAL]" in secret_skill_content


def test_unified_template_enhancements():
    """Kiểm tra các tính năng nâng cao của Lean Antigravity Template."""
    skills_dir = BASE_DIR / ".agent" / "skills"
    assert skills_dir.exists(), "Thư mục skills không tồn tại!"

    # 1. Kiểm tra hàm kiểm tra camelCase/snake_case trong verify_contracts
    from scripts.verify_contracts import is_camel_case, is_snake_case

    assert is_camel_case("userEmail") is True
    assert is_camel_case("user_email") is False
    assert is_snake_case("user_email") is True

    # 2. Kiểm tra User Guide và Playbook
    user_guide = (BASE_DIR / "docs" / "company" / "USER_GUIDE.md").read_text(
        encoding="utf-8"
    )
    assert "Gate 1" in user_guide and "Gate 2" in user_guide and "Gate 3" in user_guide

    playbook = (BASE_DIR / "docs" / "company" / "PLAYBOOK.md").read_text(
        encoding="utf-8"
    )
    assert "Quality Gates" in playbook
    assert "Self-Healing" in playbook

    # 3. Kiểm tra 100% Agent Markdown Files đều có mainAgent: true & subagent: true
    agents_dir = BASE_DIR / ".agent" / "agents"
    for md_file in agents_dir.glob("*.md"):
        content = md_file.read_text(encoding="utf-8")
        assert content.startswith("---"), f"{md_file.name} thiếu YAML frontmatter"
        parts = content.split("---", 2)
        meta = yaml.safe_load(parts[1])
        assert meta.get("mainAgent") is True, f"{md_file.name} thiếu mainAgent: true"
        assert meta.get("subagent") is True, f"{md_file.name} thiếu subagent: true"

    # 4. Kiểm tra hooks.json có đầy đủ checkpoint reminder, guardrails và post-tool-audit
    import json

    hooks_file = BASE_DIR / ".agent" / "hooks.json"
    hooks_data = json.loads(hooks_file.read_text(encoding="utf-8"))
    assert "sdlc-checkpoint-reminder" in hooks_data
    assert "vibe-coding-guardrails-reminder" in hooks_data
    assert hooks_data["post-tool-audit"]["enabled"] is True


def test_ownership_boundary_enforcement():
    """Kiểm tra script verify_ownership.py cưỡng chế ranh giới file và bảo vệ root config."""
    from scripts.verify_ownership import (
        check_files_ownership,
        check_workspace_tree,
    )

    # 1. db-dev chỉ được sửa src/db/
    res_ok = check_files_ownership("db-dev", ["src/db/models/booking.py"])
    assert res_ok["passed"] is True

    res_fail = check_files_ownership(
        "db-dev", ["src/backend/app/main.py", "pyproject.toml"]
    )
    assert res_fail["passed"] is False
    assert len(res_fail["violations"]) == 2
    rules = {v["rule"] for v in res_fail["violations"]}
    assert "PATH_BOUNDARY_VIOLATION" in rules
    assert "ROOT_CONFIG_PROTECTION" in rules

    # 2. qa-tester không được sửa code nghiệp vụ trong src/backend/app/
    res_qa_fail = check_files_ownership(
        "qa-tester", ["src/backend/app/services/user.py"]
    )
    assert res_qa_fail["passed"] is False

    res_qa_ok = check_files_ownership(
        "qa-tester",
        ["src/backend/tests/test_booking.py", "docs/specs/demo/test-report.md"],
    )
    assert res_qa_ok["passed"] is True

    # 3. tech-lead được phép sửa file cấu hình gốc
    res_tl = check_files_ownership(
        "tech-lead", ["pyproject.toml", "src/backend/app/main.py"]
    )
    assert res_tl["passed"] is True

    # 4. Cây thư mục src/ hiện tại của repo phải sạch
    tree_res = check_workspace_tree(BASE_DIR)
    assert tree_res["passed"] is True


def test_p0_configs_consistency():
    """Kiểm tra quality_gates.yaml và model_router.yaml SSOT."""
    qg_data = yaml.safe_load(
        (BASE_DIR / "config" / "quality_gates.yaml").read_text(encoding="utf-8")
    )
    g1_ids = [
        item["id"]
        for item in qg_data["quality_gates"]["gate_1_client_signoff"]["checklist"]
    ]
    assert "G1-05" in g1_ids
    g3_artifacts = qg_data["quality_gates"]["gate_3_production_readiness"][
        "artifacts_to_review"
    ]
    assert "docs/specs/{slug}/uat_checklist.md" in g3_artifacts

    mr_data = yaml.safe_load(
        (BASE_DIR / "config" / "model_router.yaml").read_text(encoding="utf-8")
    )
    assert mr_data["agents_allocation"]["devops-engineer"]["tier"] == "flash"


def test_devops_engineer_ownership_consistency():
    """Đảm bảo devops-engineer có quyền nhất quán với docker-compose.yml, .dockerignore, .env.example."""
    from scripts.verify_ownership import check_files_ownership

    res_devops_ok = check_files_ownership(
        "devops-engineer",
        ["docker-compose.yml", "infra/nginx.conf", ".dockerignore", ".env.example"],
    )
    assert (
        res_devops_ok["passed"] is True
    ), f"Unexpected violations: {res_devops_ok['violations']}"

    res_be_fail = check_files_ownership("backend-dev", ["docker-compose.yml"])
    assert res_be_fail["passed"] is False
    assert res_be_fail["violations"][0]["rule"] == "ROOT_CONFIG_PROTECTION"


def test_antigravity_workflow_canonical_alignment():
    """Đảm bảo antigravity_workflow.yaml dùng canonical kebab-case IDs cho đủ 15 agents."""
    wf_data = yaml.safe_load(
        (BASE_DIR / "antigravity_workflow.yaml").read_text(encoding="utf-8")
    )
    defined_ids: set[str] = set()
    for stage in wf_data.get("stages", []):
        for agent in stage.get("agents", []):
            agent_id = agent["id"]
            defined_ids.add(agent_id)
            assert "_" not in agent_id, f"Agent ID phải dùng kebab-case: {agent_id}"
            assert (
                BASE_DIR / agent["role_file"]
            ).exists(), f"Thiếu role_file: {agent['role_file']}"
            for dep in agent.get("depends_on", []):
                assert (
                    dep in defined_ids
                ), f"depends_on '{dep}' chưa được định nghĩa trước '{agent_id}'"

    expected_15 = {
        "account-lead",
        "lead-ba",
        "uiux-designer",
        "system-architect",
        "security-architect",
        "tech-planner",
        "db-dev",
        "frontend-dev",
        "backend-dev",
        "devops-engineer",
        "qa-tester",
        "code-reviewer",
        "tech-writer",
        "handover-lead",
        "release-engineer",
    }
    assert expected_15.issubset(defined_ids)


def test_src_ownership_partitioning():
    """Đảm bảo src/ được phân vùng chặt chẽ theo từng layer (ADR-001)."""
    from scripts.verify_ownership import check_files_ownership

    assert (
        check_files_ownership(
            "frontend-dev",
            [
                "src/frontend/src/App.tsx",
                "src/mobile/src/App.tsx",
            ],
        )["passed"]
        is True
    )
    assert (
        check_files_ownership(
            "frontend-dev", ["src/backend/app/main.py"]
        )["passed"]
        is False
    )

    assert (
        check_files_ownership(
            "backend-dev", ["src/backend/app/main.py"]
        )["passed"]
        is True
    )
    assert (
        check_files_ownership(
            "backend-dev", ["src/frontend/src/App.tsx"]
        )["passed"]
        is False
    )

    assert (
        check_files_ownership(
            "db-dev",
            [
                "src/db/models/item.py",
                "src/db/repositories/item_repo.py",
            ],
        )["passed"]
        is True
    )
    assert (
        check_files_ownership(
            "db-dev", ["src/backend/app/routers/item.py"]
        )["passed"]
        is False
    )

    assert (
        check_files_ownership(
            "devops-engineer",
            ["infra/nginx.conf", "docker-compose.yml"],
        )["passed"]
        is True
    )
    assert (
        check_files_ownership(
            "devops-engineer", ["src/backend/app/main.py"]
        )["passed"]
        is False
    )


def test_makefile_fail_fast():
    """Kiểm tra Makefile bỏ || true ở test-frontend-*."""
    makefile_text = (BASE_DIR / "Makefile").read_text(encoding="utf-8")
    assert "node scripts/run_tests.cjs || true" not in makefile_text
    assert "npm --prefix src/frontend run typecheck || true" not in makefile_text


def test_hook_guard_baseline(tmp_path: Path):
    """Kiểm tra verify_ownership.run_hook_guard hoạt động sạch trên workspace trống."""
    from scripts.verify_ownership import run_hook_guard

    (tmp_path / "src" / "backend").mkdir(parents=True)
    res = run_hook_guard(tmp_path)
    assert res["passed"] is True


def test_model_router_ssot_consistency():
    """Đảm bảo 100% agent frontmatter (.agent/agents/*.md) và legacy subteams khớp SSOT trong model_router.yaml."""
    mr_data = yaml.safe_load(
        (BASE_DIR / "config" / "model_router.yaml").read_text(encoding="utf-8")
    )
    alloc = mr_data["agents_allocation"]

    # 1. Mọi file .agent/agents/<id>.md phải khớp tier với agents_allocation
    for md_file in sorted((BASE_DIR / ".agent" / "agents").glob("*.md")):
        meta = yaml.safe_load(md_file.read_text(encoding="utf-8").split("---", 2)[1])
        aid = md_file.stem
        assert (
            aid in alloc
        ), f"Agent '{aid}' thiếu cấu hình trong model_router.yaml -> agents_allocation"
        assert (
            meta.get("model") == alloc[aid]["tier"]
        ), f"Drift model tier cho '{aid}': .md={meta.get('model')} != model_router={alloc[aid]['tier']}"

    # 2. Legacy subteams đã được sunset khỏi model_router.yaml và frontend-dev == flash
    assert (
        "subteams" not in mr_data
    ), "Legacy 'subteams' phải được gỡ bỏ khỏi model_router.yaml"
    assert alloc["frontend-dev"]["tier"] == "flash"


def test_agents_md_context_budget():
    """Đảm bảo AGENTS.md và GEMINI.md gọn nhẹ, không vượt ngưỡng 14.4KB gây truncate context."""
    agents_bytes = (BASE_DIR / "AGENTS.md").stat().st_size
    gemini_bytes = (BASE_DIR / "GEMINI.md").stat().st_size
    assert (
        agents_bytes < 12000
    ), f"AGENTS.md quá lớn ({agents_bytes} bytes), nguy cơ bị truncate!"
    assert (
        gemini_bytes < 4000
    ), f"GEMINI.md quá lớn ({gemini_bytes} bytes), gây tốn token mỗi turn!"


def test_hook_guard_secret_scanning_and_agent_ownership(tmp_path: Path):
    """Kiểm tra scan_files_for_secrets và run_hook_guard phát hiện hardcoded secrets & vi phạm ownership."""
    from scripts.verify_ownership import run_hook_guard, scan_files_for_secrets

    src_cfg = tmp_path / "src" / "backend" / "app" / "core"
    src_cfg.mkdir(parents=True)
    bad_file = src_cfg / "config.py"
    bad_file.write_text(
        'GOOGLE_KEY = "AIzaSyDummyKeyValue12345678901234567890"\n', encoding="utf-8"
    )

    violations = scan_files_for_secrets(
        ["src/backend/app/core/config.py"], root_dir=tmp_path
    )
    assert len(violations) == 1
    assert violations[0]["rule"] == "HARDCODED_SECRET_DETECTED"

    # Clean workspace check
    bad_file.write_text(
        'import os\nGOOGLE_KEY = os.getenv("GOOGLE_KEY", "")\n', encoding="utf-8"
    )
    assert (
        scan_files_for_secrets(["src/backend/app/core/config.py"], root_dir=tmp_path)
        == []
    )
    assert run_hook_guard(tmp_path)["passed"] is True


def test_hook_guard_attribution(monkeypatch, tmp_path: Path):
    """Kiểm tra hook guard nhận diện ANTIGRAVITY_SUBAGENT_ID và cảnh báo khi unattributed."""
    from scripts.verify_ownership import run_hook_guard

    # Hook guard với ANTIGRAVITY_SUBAGENT_ID phát hiện ghi chéo vùng
    (tmp_path / "src" / "backend" / "app").mkdir(parents=True)
    (tmp_path / "src" / "backend" / "app" / "main.py").write_text(
        "x = 1\n", encoding="utf-8"
    )
    monkeypatch.setenv("ANTIGRAVITY_SUBAGENT_ID", "frontend-dev")
    monkeypatch.setattr(
        "scripts.verify_ownership.get_git_changed_files",
        lambda _root: ["src/backend/app/main.py"],
    )
    res_blocked = run_hook_guard(tmp_path)
    assert res_blocked["passed"] is False
    assert res_blocked["agent_checked"] == "frontend-dev"

    # Khi không có env agent ID, hook guard ghi nhận warning nhưng không block Tech Lead
    monkeypatch.delenv("ANTIGRAVITY_SUBAGENT_ID", raising=False)
    monkeypatch.delenv("ANTIGRAVITY_AGENT_ID", raising=False)
    res_warn = run_hook_guard(tmp_path)
    assert res_warn["passed"] is True
    assert res_warn["agent_checked"] == "unattributed"
    assert len(res_warn["warnings"]) == 1


def test_ui_states_consistency_five_states():
    """Đảm bảo toàn bộ tài liệu Frontend, Fast-Track và Pipeline đồng nhất chuẩn 5 UI states."""
    targets = [
        BASE_DIR / "src" / "frontend" / "AGENTS.md",
        BASE_DIR / ".agent" / "agents" / "fast-track-squad.md",
        BASE_DIR / ".agent" / "skills" / "frontend-vite" / "SKILL.md",
        BASE_DIR / "templates" / "specs" / "prd-template.md",
        BASE_DIR / "templates" / "specs" / "plan-template.md",
        BASE_DIR / "templates" / "specs" / "test-report-template.md",
        BASE_DIR / "templates" / "specs" / "review-report-template.md",
    ]
    for path in targets:
        content = path.read_text(encoding="utf-8")
        assert (
            "4 trạng thái" not in content
        ), f"Phát hiện '4 trạng thái' lỗi thời trong {path}"
        assert (
            "4 UI states" not in content
        ), f"Phát hiện '4 UI states' lỗi thời trong {path}"
        assert (
            "5 trạng thái" in content or "5 UI states" in content
        ), f"Thiếu chuẩn '5 trạng thái' / '5 UI states' trong {path}"


def test_squad_orchestrators_and_ownership_consistency():
    """Đảm bảo 5 Squad Orchestrators có đủ quyền điều phối subagent và mọi agent đều có trong AGENT_OWNERSHIP_RULES."""
    from scripts.register_agents import load_all_agents
    from scripts.verify_ownership import AGENT_OWNERSHIP_RULES

    agents = load_all_agents()
    squad_names = {
        "discovery-squad",
        "architecture-squad",
        "dev-squad",
        "qa-squad",
        "release-squad",
    }
    required_orch_tools = {"invoke_subagent", "send_message", "manage_subagents"}

    for ag in agents:
        name = ag["name"]
        assert (
            name in AGENT_OWNERSHIP_RULES
        ), f"Agent '{name}' thiếu trong verify_ownership.AGENT_OWNERSHIP_RULES"
        if name in squad_names:
            tools = set(ag.get("tools", []))
            missing = required_orch_tools - tools
            assert not missing, f"Squad '{name}' thiếu tools điều phối: {missing}"

    pipeline_doc = (
        BASE_DIR / ".agent" / "skills" / "team-pipeline" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert (
        "release-squad" in pipeline_doc
    ), "team-pipeline/SKILL.md Bước 5 phải tích hợp release-squad"


def test_verify_ownership_parallel_wave1_execution():
    """Kiểm tra cơ chế parallel_agents và exclude_prefixes ở Wave 1 không làm bypass PROTECTED_ROOT_FILES."""
    from scripts.verify_ownership import check_files_ownership

    # 1. Wave 1: db-dev + frontend-dev chạy song song -> hợp lệ khi có --parallel-agents frontend-dev
    wave1_files = [
        "src/db/models/booking.py",
        "src/db/repositories/booking_repo.py",
        "src/frontend/src/components/BookingCard.tsx",
        "src/mobile/src/screens/BookingScreen.tsx",
    ]
    res_ok = check_files_ownership(
        agent_id="db-dev",
        files=wave1_files,
        parallel_agents=["frontend-dev"],
    )
    assert res_ok["passed"] is True, f"Mong đợi pass ở Wave 1 song song: {res_ok}"
    assert sorted(res_ok["skipped_parallel_files"]) == [
        "src/frontend/src/components/BookingCard.tsx",
        "src/mobile/src/screens/BookingScreen.tsx",
    ]

    # 2. Vẫn phải chặn file ngoài vùng của cả db-dev lẫn frontend-dev (vd: src/backend/)
    res_leak = check_files_ownership(
        agent_id="db-dev",
        files=wave1_files + ["src/backend/app/api/v1/bookings.py"],
        parallel_agents=["frontend-dev"],
    )
    assert res_leak["passed"] is False
    assert any(
        v["rule"] == "PATH_BOUNDARY_VIOLATION"
        and v["file"] == "src/backend/app/api/v1/bookings.py"
        for v in res_leak["violations"]
    )

    # 3. Tuyệt đối KHÔNG miễn trừ PROTECTED_ROOT_FILES (kể cả src/frontend/package.json khi frontend-dev chạy song song)
    res_root = check_files_ownership(
        agent_id="db-dev",
        files=wave1_files + ["src/frontend/package.json"],
        parallel_agents=["frontend-dev"],
    )
    assert res_root["passed"] is False
    assert any(
        v["rule"] == "ROOT_CONFIG_PROTECTION"
        and v["file"] == "src/frontend/package.json"
        for v in res_root["violations"]
    )

    # 4. Hỗ trợ exclude_prefixes thủ công
    res_excl = check_files_ownership(
        agent_id="db-dev",
        files=["src/db/models/user.py", "src/frontend/src/app/page.tsx"],
        exclude_prefixes=["src/frontend/"],
    )
    assert res_excl["passed"] is True
    assert res_excl["skipped_parallel_files"] == ["src/frontend/src/app/page.tsx"]


def test_frontend_package_json_and_eslint_toolchain():
    """Đảm bảo src/frontend/package.json và preset Next.js có đủ devDependencies cho lint & jest."""
    import json

    pkg_path = BASE_DIR / "src" / "frontend" / "package.json"
    pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    dev_deps = pkg.get("devDependencies", {})
    scripts = pkg.get("scripts", {})

    assert "lint" in scripts
    assert "test:jest" in scripts
    for required_pkg in ("eslint", "eslint-config-next", "jest", "ts-jest", "@types/jest"):
        assert (
            required_pkg in dev_deps
        ), f"src/frontend/package.json thiếu devDependency: {required_pkg}"

    eslintrc = BASE_DIR / "src" / "frontend" / ".eslintrc.json"
    assert eslintrc.exists(), "Thiếu src/frontend/.eslintrc.json cho next lint non-interactive"
    preset_eslintrc = (
        BASE_DIR / "templates" / "presets" / "frontend-nextjs" / ".eslintrc.json"
    )
    assert preset_eslintrc.exists(), "Thiếu templates/presets/frontend-nextjs/.eslintrc.json"


def test_gate_3_enforces_strict_smoke_test(monkeypatch, tmp_path: Path):
    """Đảm bảo Gate 3 bắt buộc smoke_test.py --strict và chặn APPROVED nếu thất bại."""
    from scripts import bundle_release, generate_gate_review

    monkeypatch.setattr(generate_gate_review, "BASE_DIR", tmp_path)

    # 1. Khi smoke_test.py --strict thất bại -> block APPROVED, hạ xuống REVISION_REQUESTED
    monkeypatch.setattr(
        generate_gate_review,
        "verify_gate_3_strict",
        lambda: (False, "Missing node_modules in strict mode"),
    )
    blocked_file = generate_gate_review.generate_gate_review(
        gate_key_input="3",
        feature_slug="strict-test",
        status="APPROVED",
    )
    blocked_text = blocked_file.read_text(encoding="utf-8")
    assert "**REVISION_REQUESTED**" in blocked_text
    assert "GATE 3 STRICT GUARD" in blocked_text

    # 2. Khi smoke_test.py --strict đạt -> cho phép APPROVED
    monkeypatch.setattr(
        generate_gate_review,
        "verify_gate_3_strict",
        lambda: (True, ""),
    )
    approved_file = generate_gate_review.generate_gate_review(
        gate_key_input="3",
        feature_slug="strict-test",
        status="APPROVED",
    )
    assert "**APPROVED**" in approved_file.read_text(encoding="utf-8")

    # 3. bundle_release.run_smoke_test mặc định chạy với --strict
    captured_cmds = []

    class _DummyRes:
        returncode = 0

    def _fake_run(cmd, cwd=None, **kwargs):  # noqa: ARG001
        captured_cmds.append(cmd)
        return _DummyRes()

    monkeypatch.setattr(bundle_release.subprocess, "run", _fake_run)
    assert bundle_release.run_smoke_test() is True
    assert captured_cmds and "--strict" in captured_cmds[0]

    # 4. quality_gates.yaml khai báo strict_smoke_command cho Gate 3
    gates_cfg = yaml.safe_load(
        (BASE_DIR / "config" / "quality_gates.yaml").read_text(encoding="utf-8")
    )
    gate3 = gates_cfg["quality_gates"]["gate_3_production_readiness"]
    assert "--strict" in gate3.get("strict_smoke_command", "")


def test_doctor_diagnostics_and_makefile_target(tmp_path: Path):
    """Đảm bảo scripts/doctor.py kiểm tra được trạng thái môi trường và có target trong Makefile."""
    from scripts.doctor import run_diagnostics

    report = run_diagnostics(tmp_path)
    assert "offline_ready" in report
    assert "strict_gate3_ready" in report
    assert any(c["id"] == "python_packages" for c in report["checks"])
    assert "doctor:" in (BASE_DIR / "Makefile").read_text(encoding="utf-8")


def test_spec_templates_single_source_of_truth():
    """Đảm bảo không còn bản sao template trùng lặp tại team-pipeline/resources và mọi liên kết đều trỏ về templates/specs/."""
    dup_dir = BASE_DIR / ".agent" / "skills" / "team-pipeline" / "resources"
    assert not dup_dir.exists(), (
        "Không được duy trì bản sao template trùng lặp tại .agent/skills/team-pipeline/resources/"
    )

    skill_md = (
        BASE_DIR / ".agent" / "skills" / "team-pipeline" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "resources/" not in skill_md
    for tmpl in (
        "prd-template.md",
        "plan-template.md",
        "test-report-template.md",
        "review-report-template.md",
    ):
        assert f"templates/specs/{tmpl}" in skill_md
        assert (BASE_DIR / "templates" / "specs" / tmpl).exists()


def test_antigravity_workflow_syncs_with_agents_and_router():
    """Đảm bảo mọi rule, agent, role_file và skill_dir trong antigravity_workflow.yaml khớp 1:1 với .agent/ và model_router.yaml."""
    workflow = yaml.safe_load(
        (BASE_DIR / "antigravity_workflow.yaml").read_text(encoding="utf-8")
    )
    router_cfg = yaml.safe_load(
        (BASE_DIR / "config" / "model_router.yaml").read_text(encoding="utf-8")
    )
    agents_alloc = router_cfg.get("agents_allocation", {})

    for rule_rel in workflow.get("global_rules", []):
        assert (BASE_DIR / rule_rel).exists(), f"Thiếu global rule: {rule_rel}"

    for stage in workflow.get("stages", []):
        for agent in stage.get("agents", []):
            agent_id = agent["id"]
            assert agent_id in agents_alloc, (
                f"Agent '{agent_id}' trong antigravity_workflow.yaml chưa khai báo ở model_router.yaml"
            )
            assert (BASE_DIR / ".agent" / "agents" / f"{agent_id}.md").exists(), (
                f"Thiếu spec .agent/agents/{agent_id}.md"
            )
            role_file = agent.get("role_file")
            if role_file:
                assert (BASE_DIR / role_file).exists(), (
                    f"Thiếu role_file: {role_file}"
                )
            skill_dir = agent.get("skill_dir")
            if skill_dir:
                assert (BASE_DIR / skill_dir / "SKILL.md").exists(), (
                    f"Thiếu SKILL.md tại: {skill_dir}"
                )


def test_hook_guard_root_config_protection(monkeypatch, tmp_path: Path):
    """Kiểm tra cảnh báo và chế độ strict cho PROTECTED_ROOT_FILES khi unattributed."""
    from scripts.verify_ownership import run_hook_guard

    (tmp_path / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
    monkeypatch.delenv("ANTIGRAVITY_SUBAGENT_ID", raising=False)
    monkeypatch.delenv("ANTIGRAVITY_AGENT_ID", raising=False)
    monkeypatch.delenv("SUBAGENT_ID", raising=False)
    monkeypatch.delenv("HOOK_STRICT_ROOT_GUARD", raising=False)
    monkeypatch.setattr(
        "scripts.verify_ownership.get_git_changed_files",
        lambda _root: ["pyproject.toml"],
    )

    res_warn = run_hook_guard(tmp_path)
    assert res_warn["passed"] is True
    assert res_warn["root_config_touched"] == ["pyproject.toml"]
    assert any("[ROOT-CONFIG-GUARD]" in w for w in res_warn["warnings"])

    monkeypatch.setenv("HOOK_STRICT_ROOT_GUARD", "1")
    res_strict = run_hook_guard(tmp_path)
    assert res_strict["passed"] is False
    assert any(
        v["rule"] == "PROTECTED_ROOT_CONFIG_UNATTRIBUTED"
        for v in res_strict["violations"]
    )


def test_smoke_test_tier_terminology_sync():
    """Đảm bảo tài liệu QA/Pipeline đồng bộ chuẩn 8 tầng smoke_test.py và --strict ở Gate 3."""
    targets = [
        BASE_DIR / ".agent" / "skills" / "team-pipeline" / "SKILL.md",
        BASE_DIR / ".agent" / "agents" / "qa-tester.md",
        BASE_DIR / ".agent" / "skills" / "test_runner_suite" / "SKILL.md",
    ]
    for path in targets:
        content = path.read_text(encoding="utf-8")
        lowered = content.lower()
        assert "chuỗi kiểm tra 4 tầng" not in lowered, f"Thuật ngữ cũ 4 tầng trong {path}"
        assert "8 tầng" in lowered, f"Thiếu chuẩn '8 tầng' trong {path}"
        assert "--strict" in content, f"Thiếu yêu cầu '--strict' trong {path}"

    wf_text = (BASE_DIR / "antigravity_workflow.yaml").read_text(encoding="utf-8")
    assert "${feature_name}" not in wf_text
    assert "${slug}" in wf_text


def test_telemetry_calculation():
    """Kiểm tra module telemetry.py tính toán chính xác chi phí token và tỷ lệ tiết kiệm."""
    from scripts.telemetry import calculate_telemetry

    data = calculate_telemetry("test-slug")
    assert "total_tokens_estimated" in data
    assert data["total_tokens_estimated"] > 0
    assert data["cost_savings_percent"] > 0
    assert "tier_breakdown" in data
    assert "pro" in data["tier_breakdown"]
    assert "flash" in data["tier_breakdown"]


def test_air_gapped_typescript_validator():
    """Kiểm tra verify_typescript_offline.py phát hiện lỗi cú pháp và strict rules."""
    from scripts.verify_typescript_offline import run_air_gapped_check

    passed, summary = run_air_gapped_check(strict=True)
    assert passed is True, f"Air-gapped TS check thất bại: {summary['total_violations']}"
    assert summary["total_files"] >= 14


def test_migration_rollback_quarantine(tmp_path: Path, monkeypatch):
    """Kiểm tra cơ chế cô lập tệp migration lỗi sang dist/quarantine_migrations/."""
    from scripts import verify_migrations

    test_versions = tmp_path / "versions"
    test_versions.mkdir()
    test_quarantine = tmp_path / "quarantine"

    monkeypatch.setattr(verify_migrations, "VERSIONS_DIR", test_versions)
    monkeypatch.setattr(verify_migrations, "QUARANTINE_DIR", test_quarantine)

    good_file = test_versions / "0001_base.py"
    good_file.write_text("revision = '0001'\ndown_revision = None\n", encoding="utf-8")

    bad_file = test_versions / "0002_corrupt.py"
    bad_file.write_text("revision = '0002'\ndown_revision = 'non_existent'\n", encoding="utf-8")

    # Kiểm tra phát hiện lỗi
    _, errors = verify_migrations.verify_migration_chain()
    assert len(errors) > 0

    # Kích hoạt rollback
    isolated, remaining = verify_migrations.rollback_faulty_migrations(errors)
    assert len(isolated) == 1
    assert not bad_file.exists(), "Tệp migration lỗi phải bị di dời khỏi versions/"
    assert len(remaining) == 0, "Đồ thị DAG phải phục hồi về trạng thái hợp lệ"
    assert good_file.exists(), "Tệp migration hợp lệ không được bị ảnh hưởng"


def test_verify_migrations_strict_fails_on_drift(monkeypatch, tmp_path: Path):
    """Đảm bảo verify_migrations.py --strict fail-fast (exit code 1) khi có schema drift."""
    import sys

    from scripts import verify_migrations

    monkeypatch.setattr(verify_migrations, "verify_alembic_structure", lambda: [])
    monkeypatch.setattr(verify_migrations, "verify_migration_chain", lambda: ([], []))
    monkeypatch.setattr(
        verify_migrations,
        "check_schema_drift",
        lambda: ["Alembic Schema Drift detected (simulated)"],
    )

    monkeypatch.setattr(sys, "argv", ["verify_migrations.py"])
    assert verify_migrations.main() == 0

    monkeypatch.setattr(sys, "argv", ["verify_migrations.py", "--strict"])
    assert verify_migrations.main() == 1


def test_verify_ownership_snapshot_hash_attribution(tmp_path: Path):
    """Đảm bảo snapshot SHA256 chỉ trả về file thực sự biến đổi sau khi chụp."""
    from scripts.verify_ownership import (
        check_files_ownership,
        get_snapshot_changed_files,
        save_ownership_snapshot,
    )

    (tmp_path / "src" / "frontend").mkdir(parents=True)
    (tmp_path / "src" / "db").mkdir(parents=True)
    fe_file = tmp_path / "src" / "frontend" / "app.tsx"
    fe_file.write_text("export const A = 1;\n", encoding="utf-8")

    # Chụp snapshot sau khi frontend-dev đã sửa app.tsx
    save_ownership_snapshot(tmp_path, "pre_db")

    # db-dev chỉ sửa đúng vùng src/db/
    db_file = tmp_path / "src" / "db" / "model.py"
    db_file.write_text("class Item: pass\n", encoding="utf-8")

    changed = get_snapshot_changed_files(tmp_path, "pre_db")
    assert changed == ["src/db/model.py"]
    res = check_files_ownership("db-dev", changed, root_dir=tmp_path)
    assert res["passed"] is True

    # Nếu db-dev chạm vào file frontend sau snapshot, phải bắt được vi phạm
    fe_file.write_text("export const A = 2;\n", encoding="utf-8")
    changed_after = get_snapshot_changed_files(tmp_path, "pre_db")
    assert "src/frontend/app.tsx" in changed_after
    res_fail = check_files_ownership("db-dev", changed_after, root_dir=tmp_path)
    assert res_fail["passed"] is False






