#!/usr/bin/env python3
"""
数据库迁移脚本：为Invoice表添加file_hash列
"""
import sqlite3
import os

def migrate_database():
    """为Invoice表添加file_hash列"""
    db_path = "data/db/invoices.db"
    
    if not os.path.exists(db_path):
        print(f"数据库文件不存在: {db_path}")
        return
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 检查是否已经存在file_hash列
        cursor.execute("PRAGMA table_info(invoice)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'file_hash' not in columns:
            # 添加file_hash列
            cursor.execute("ALTER TABLE invoice ADD COLUMN file_hash TEXT")
            print("✅ 成功添加file_hash列到invoice表")
            
            # 创建索引
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoice_file_hash ON invoice(file_hash)")
            print("✅ 成功创建file_hash索引")
            
            conn.commit()
        else:
            print("ℹ️  file_hash列已存在，跳过迁移")
            
    except Exception as e:
        print(f"❌ 迁移失败: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    migrate_database()