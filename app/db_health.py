#!/usr/bin/env python3
"""
数据库健康检查和修复工具
用于诊断和解决SQLite数据库锁定问题
"""

import sqlite3
import os
import time
from pathlib import Path
from typing import Dict, List, Any
from sqlalchemy import text
try:
    from .database import engine, DATABASE_URL
    from .logging_config import get_logger
except ImportError:
    # 处理直接运行时的导入问题
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from app.database import engine, DATABASE_URL
    from app.logging_config import get_logger

logger = get_logger(__name__)

class DatabaseHealthChecker:
    """数据库健康检查器"""
    
    def __init__(self):
        self.db_path = DATABASE_URL.replace("sqlite:///", "")
        
    def check_database_health(self) -> Dict[str, Any]:
        """检查数据库健康状态"""
        health_report = {
            "database_exists": False,
            "database_accessible": False,
            "wal_mode_enabled": False,
            "foreign_keys_enabled": False,
            "active_connections": 0,
            "database_size_mb": 0,
            "wal_file_size_mb": 0,
            "integrity_check": False,
            "recommendations": []
        }
        
        try:
            # 检查数据库文件是否存在
            if os.path.exists(self.db_path):
                health_report["database_exists"] = True
                health_report["database_size_mb"] = round(os.path.getsize(self.db_path) / 1024 / 1024, 2)
                
                # 检查WAL文件
                wal_path = self.db_path + "-wal"
                if os.path.exists(wal_path):
                    health_report["wal_file_size_mb"] = round(os.path.getsize(wal_path) / 1024 / 1024, 2)
            
            # 尝试连接数据库
            with sqlite3.connect(self.db_path, timeout=5) as conn:
                cursor = conn.cursor()
                health_report["database_accessible"] = True
                
                # 检查WAL模式
                cursor.execute("PRAGMA journal_mode")
                journal_mode = cursor.fetchone()[0]
                health_report["wal_mode_enabled"] = journal_mode.upper() == "WAL"
                
                # 检查外键约束（通过SQLAlchemy引擎以确保使用正确的连接设置）
                try:
                    with engine.connect() as sqlalchemy_conn:
                        result = sqlalchemy_conn.execute(text("PRAGMA foreign_keys"))
                        foreign_keys = result.fetchone()[0]
                        health_report["foreign_keys_enabled"] = bool(foreign_keys)
                except Exception as e:
                    logger.warning(f"无法通过SQLAlchemy检查外键状态，使用直接连接: {e}")
                    cursor.execute("PRAGMA foreign_keys")
                    foreign_keys = cursor.fetchone()[0]
                    health_report["foreign_keys_enabled"] = bool(foreign_keys)
                
                # 数据库完整性检查
                cursor.execute("PRAGMA integrity_check")
                integrity_result = cursor.fetchone()[0]
                health_report["integrity_check"] = integrity_result == "ok"
                
                # 检查活跃连接（通过SQLAlchemy）
                try:
                    with engine.connect() as sqlalchemy_conn:
                        result = sqlalchemy_conn.execute(text("SELECT 1"))
                        health_report["active_connections"] = engine.pool.checkedout()
                except Exception as e:
                    logger.warning(f"无法通过SQLAlchemy检查连接: {e}")
                
        except sqlite3.OperationalError as e:
            logger.error(f"数据库操作错误: {e}")
            health_report["recommendations"].append(f"数据库锁定或损坏: {e}")
        except Exception as e:
            logger.error(f"数据库健康检查失败: {e}")
            health_report["recommendations"].append(f"检查失败: {e}")
        
        # 生成建议
        self._generate_recommendations(health_report)
        
        return health_report
    
    def _generate_recommendations(self, health_report: Dict[str, Any]):
        """生成修复建议"""
        recommendations = health_report["recommendations"]
        
        if not health_report["database_exists"]:
            recommendations.append("数据库文件不存在，需要初始化数据库")
        
        if not health_report["database_accessible"]:
            recommendations.append("数据库无法访问，可能被锁定或损坏")
        
        if not health_report["wal_mode_enabled"]:
            recommendations.append("建议启用WAL模式以支持并发访问")
        
        if not health_report["foreign_keys_enabled"]:
            recommendations.append("建议启用外键约束")
        
        if health_report["wal_file_size_mb"] > 100:
            recommendations.append("WAL文件过大，建议执行VACUUM操作")
        
        if not health_report["integrity_check"]:
            recommendations.append("数据库完整性检查失败，数据可能损坏")
        
        if health_report["active_connections"] > 10:
            recommendations.append("活跃连接数过多，可能存在连接泄漏")
    
    def fix_database_issues(self) -> Dict[str, bool]:
        """修复数据库问题"""
        fix_results = {
            "wal_mode_enabled": False,
            "foreign_keys_enabled": False,
            "vacuum_completed": False,
            "checkpoint_completed": False
        }
        
        try:
            with sqlite3.connect(self.db_path, timeout=30) as conn:
                cursor = conn.cursor()
                
                # 启用WAL模式
                try:
                    cursor.execute("PRAGMA journal_mode=WAL")
                    fix_results["wal_mode_enabled"] = True
                    logger.info("WAL模式已启用")
                except Exception as e:
                    logger.error(f"启用WAL模式失败: {e}")
                
                # 启用外键约束
                try:
                    cursor.execute("PRAGMA foreign_keys=ON")
                    fix_results["foreign_keys_enabled"] = True
                    logger.info("外键约束已启用")
                except Exception as e:
                    logger.error(f"启用外键约束失败: {e}")
                
                # 执行检查点操作
                try:
                    cursor.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                    fix_results["checkpoint_completed"] = True
                    logger.info("WAL检查点操作完成")
                except Exception as e:
                    logger.error(f"WAL检查点操作失败: {e}")
                
                # 执行VACUUM操作（谨慎使用）
                try:
                    cursor.execute("VACUUM")
                    fix_results["vacuum_completed"] = True
                    logger.info("VACUUM操作完成")
                except Exception as e:
                    logger.error(f"VACUUM操作失败: {e}")
                
        except Exception as e:
            logger.error(f"修复数据库问题失败: {e}")
        
        return fix_results
    
    def force_unlock_database(self) -> bool:
        """强制解锁数据库（危险操作）"""
        try:
            # 关闭所有SQLAlchemy连接
            engine.dispose()
            
            # 等待一段时间
            time.sleep(2)
            
            # 尝试直接连接并执行简单查询
            with sqlite3.connect(self.db_path, timeout=1) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                if result:
                    logger.info("数据库解锁成功")
                    return True
        except Exception as e:
            logger.error(f"强制解锁数据库失败: {e}")
        
        return False
    
    def backup_database(self, backup_path: str = None) -> str:
        """备份数据库"""
        if not backup_path:
            timestamp = int(time.time())
            backup_path = f"{self.db_path}.backup.{timestamp}"
        
        try:
            # 使用SQLite的备份API
            with sqlite3.connect(self.db_path) as source:
                with sqlite3.connect(backup_path) as backup:
                    source.backup(backup)
            
            logger.info(f"数据库备份完成: {backup_path}")
            return backup_path
        except Exception as e:
            logger.error(f"数据库备份失败: {e}")
            raise


def check_and_fix_database():
    """检查并修复数据库问题的便捷函数"""
    checker = DatabaseHealthChecker()
    
    print("🔍 开始数据库健康检查...")
    health_report = checker.check_database_health()
    
    print("\n📊 数据库健康报告:")
    for key, value in health_report.items():
        if key != "recommendations":
            print(f"  {key}: {value}")
    
    if health_report["recommendations"]:
        print("\n⚠️  发现问题:")
        for rec in health_report["recommendations"]:
            print(f"  - {rec}")
        
        print("\n🔧 开始修复...")
        fix_results = checker.fix_database_issues()
        
        print("\n✅ 修复结果:")
        for key, value in fix_results.items():
            status = "成功" if value else "失败"
            print(f"  {key}: {status}")
    else:
        print("\n✅ 数据库健康状态良好")
    
    return health_report


if __name__ == "__main__":
    check_and_fix_database()