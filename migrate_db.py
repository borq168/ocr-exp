#!/usr/bin/env python3
"""
手动执行数据库迁移脚本
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import migrate_database

if __name__ == "__main__":
    print("开始数据库迁移...")
    migrate_database()
    print("迁移完成")
