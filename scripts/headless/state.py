#!/usr/bin/env python3
"""
state.py — Trạng Thái SDLC State Machine & Quality Gate Decisions
Thuộc hệ thống AI-Vibe-Coding (Antigravity 2.0).
"""

import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class SDLCPhase(StrEnum):
    INITIALIZATION = "initialization"
    DISCOVERY = "discovery"
    GATE_1_PRD = "gate_1_prd"
    ARCHITECTURE = "architecture"
    GATE_2_ARCHITECTURE = "gate_2_architecture"
    ENGINEERING = "engineering"
    QA_VERIFICATION = "qa_verification"
    GATE_3_DEPLOY = "gate_3_deploy"
    RELEASE_HANDOVER = "release_handover"
    COMPLETED = "completed"
    FAILED = "failed"


class GateDecisionStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REVISION_REQUESTED = "revision_requested"
    REJECTED = "rejected"


class GateDecision(BaseModel):
    gate_id: str
    reviewer: str
    status: GateDecisionStatus = GateDecisionStatus.PENDING
    feedback: str | None = None
    timestamp: str = Field(default_factory=lambda: datetime.datetime.now().isoformat())


class SDLCState(BaseModel):
    project_name: str
    raw_requirements: str
    current_phase: SDLCPhase = SDLCPhase.INITIALIZATION

    # Hồ sơ công nghệ của Tech Lead
    tech_lead_profile: dict[str, Any] = Field(default_factory=dict)

    # Quyết định công nghệ do Architect lựa chọn
    selected_tech_stack: dict[str, Any] = Field(default_factory=dict)

    # Danh sách đường dẫn các artifact đã tạo
    artifacts: dict[str, str] = Field(default_factory=dict)

    # Các quyết định phê duyệt tại 3 Quality Gates
    gate_decisions: dict[str, GateDecision] = Field(default_factory=dict)

    # Lịch sử phản hồi và vòng lặp sửa lỗi
    review_feedback_history: list[dict[str, Any]] = Field(default_factory=list)
    qa_defect_count: int = 0
    current_iteration: int = 1
    max_iterations: int = 3

    # Trạng thái hoàn tất
    is_success: bool = False
    notes: str | None = None

    # Nền tảng Frontend mục tiêu ('auto', 'web', 'mobile')
    platform: str = "auto"

    # Đo lường thời gian thực thi & Telemetry từng Sub-Team/Phase
    phase_timings: dict[str, dict[str, Any]] = Field(default_factory=dict)
    telemetry_metrics: dict[str, Any] = Field(default_factory=dict)
