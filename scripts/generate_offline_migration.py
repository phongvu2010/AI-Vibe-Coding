#!/usr/bin/env python3
"""generate_offline_migration.py (Single Source of Truth).

Công cụ tự động tạo revision Alembic Migration ngoại tuyến (Offline Migration Generator).
Cho phép sinh file migration mới nối tiếp head hiện tại mà không cần kết nối tới database sống.

Usage:
    python3 scripts/generate_offline_migration.py <slug_name>
"""

import datetime
import re
import sys
import uuid
from pathlib import Path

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
DEFAULT_VERSIONS_DIR = ROOT_DIR / "src" / "db" / "migrations" / "versions"


def find_current_head(versions_dir: Path = DEFAULT_VERSIONS_DIR) -> str | None:
    """Tìm revision ID của head hiện tại trong versions_dir dựa trên đồ thị DAG."""
    if not versions_dir.exists():
        return None

    revisions: dict[str, str] = {}
    down_revisions: dict[str, str | None] = {}

    for file in sorted(versions_dir.glob("*.py")):
        if file.name.startswith("__"):
            continue
        content = file.read_text(encoding="utf-8")
        rev_match = re.search(
            r"revision\s*(?::\s*str)?\s*=\s*['\"]([^'\"]+)['\"]", content
        )
        down_match = re.search(
            r"down_revision\s*(?::\s*[^=]+)?\s*=\s*(['\"][^'\"]+['\"]|None)",
            content,
        )

        if rev_match:
            rev_id = rev_match.group(1)
            down_id = None
            if down_match and down_match.group(1) != "None":
                down_id = down_match.group(1).strip("'\"")
            revisions[rev_id] = file.name
            down_revisions[rev_id] = down_id

    if not revisions:
        return None

    # Head là revision không xuất hiện trong bất kỳ down_revision nào
    referenced_as_down = set(down_revisions.values())
    heads = [r for r in revisions if r not in referenced_as_down]
    if heads:
        return heads[-1]
    return list(revisions.keys())[-1]


def create_migration(slug: str, versions_dir: Path = DEFAULT_VERSIONS_DIR) -> str:
    """Tạo file migration Alembic mới với revision ID 12-hex chuẩn và down_revision nối tiếp head."""
    versions_dir.mkdir(parents=True, exist_ok=True)
    slug_clean = re.sub(r"[^a-zA-Z0-9_]+", "_", slug.strip().lower()).strip("_")
    if not slug_clean:
        slug_clean = "new_feature"

    rev_id = uuid.uuid4().hex[:12]
    current_head = find_current_head(versions_dir)
    down_rev_repr = f"'{current_head}'" if current_head else "None"

    file_path = versions_dir / f"{rev_id}_{slug_clean}.py"
    now_str = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d %H:%M:%S.000000")

    template = f'''"""{slug_clean}

Revision ID: {rev_id}
Revises: {current_head or "None"}
Create Date: {now_str}

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import Uuid

# revision identifiers, used by Alembic.
revision: str = "{rev_id}"
down_revision: Union[str, None] = {down_rev_repr}
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # TODO (db-dev): Add table creation and indexes matching src/db/models/
    # Example:
    # op.create_table(
    #     "{slug_clean}",
    #     sa.Column("id", Uuid, primary_key=True),
    #     sa.Column("title", sa.String(255), nullable=False),
    #     sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    #     sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    # )
    # op.create_index(op.f("ix_{slug_clean}_title"), "{slug_clean}", ["title"], unique=False)
    pass


def downgrade() -> None:
    # TODO (db-dev): Add reverse operations
    # Example:
    # op.drop_index(op.f("ix_{slug_clean}_title"), table_name="{slug_clean}")
    # op.drop_table("{slug_clean}")
    pass
'''

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(template)

    print(f"✅ [MIGRATION GENERATOR] Đã tạo revision mới: {rev_id}")
    print(f"   • Tệp: {file_path}")
    print(f"   • Down Revision (tiền nhiệm): {current_head or 'None'}")
    return str(file_path)


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 scripts/generate_offline_migration.py <slug_name>")
        sys.exit(1)
    create_migration(sys.argv[1])


if __name__ == "__main__":
    main()
