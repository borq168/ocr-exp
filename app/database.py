"""
数据库连接和配置
"""
import os
from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy import event
from sqlalchemy.engine import Engine
import sqlite3

# SQLite数据库配置
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/db/invoices.db")

# 创建引擎
engine = create_engine(
    DATABASE_URL,
    echo=True if os.getenv("DEBUG") else False,
    connect_args={
        "check_same_thread": False,
        "timeout": 30,  # 30秒超时
        "isolation_level": None  # 启用autocommit模式
    },
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
    pool_recycle=3600,  # 1小时回收连接
    pool_pre_ping=True  # 连接前检查
)


# 启用SQLite外键约束和WAL模式
@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """设置SQLite的PRAGMA参数"""
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        # 启用外键约束
        cursor.execute("PRAGMA foreign_keys=ON")
        # 启用WAL模式以支持并发读写
        cursor.execute("PRAGMA journal_mode=WAL")
        # 设置同步模式为NORMAL以提高性能
        cursor.execute("PRAGMA synchronous=NORMAL")
        # 设置缓存大小
        cursor.execute("PRAGMA cache_size=10000")
        # 设置临时存储为内存
        cursor.execute("PRAGMA temp_store=memory")
        # 设置忙等待超时
        cursor.execute("PRAGMA busy_timeout=30000")  # 30秒
        cursor.close()


def create_db_and_tables():
    """创建数据库表"""
    SQLModel.metadata.create_all(engine)


def migrate_database():
    """数据库迁移 - 添加新列"""
    import sqlite3
    
    # 直接使用sqlite3连接
    db_path = DATABASE_URL.replace("sqlite:///", "")
    
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            
            # 检查是否存在recognition_status列
            cursor.execute("PRAGMA table_info(invoice)")
            columns = [row[1] for row in cursor.fetchall()]
            
            if 'recognition_status' not in columns:
                print("添加recognition_status列...")
                cursor.execute("ALTER TABLE invoice ADD COLUMN recognition_status TEXT DEFAULT 'COMPLETE'")
                conn.commit()
                print("数据库迁移完成")
            else:
                print("recognition_status列已存在，跳过迁移")
                
    except Exception as e:
        print(f"数据库迁移失败: {e}")


def get_session():
    """获取数据库会话"""
    with Session(engine) as session:
        yield session