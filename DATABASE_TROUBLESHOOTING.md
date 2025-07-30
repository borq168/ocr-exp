# 数据库故障排除指南

本文档提供了解决SQLite数据库锁定和相关问题的详细指南。

## 常见错误

### 1. 数据库锁定错误

```
(sqlite3.OperationalError) database is locked
[SQL: UPDATE invoice SET recognition_status=? WHERE invoice.id = ?]
```

**原因分析：**

- 多个进程或线程同时访问数据库
- 长时间持有数据库连接
- 未正确关闭数据库连接
- 数据库文件权限问题
- WAL模式未启用导致并发访问冲突

## 解决方案

### 快速修复

1. **检查数据库健康状态**

   ```bash
   uv run python app/cli.py db health
   ```

2. **自动修复数据库问题**

   ```bash
   uv run python app/cli.py db fix
   ```

3. **重启应用服务**

   ```bash
   # 如果使用Docker
   docker-compose restart backend

   # 如果直接运行
   pkill -f "uvicorn.*main:app"
   uv run uvicorn app.main:app --reload
   ```

### 详细诊断步骤

#### 步骤1：检查数据库状态

```bash
# 检查数据库健康状态
uv run python app/cli.py db health
```

输出示例：

```
📊 数据库健康报告:
  database_exists: ✅ True
  database_accessible: ✅ True
  wal_mode_enabled: ❌ False
  foreign_keys_enabled: ✅ True
  active_connections: 3
  database_size_mb: 15.2
  wal_file_size_mb: 0
  integrity_check: ✅ True

⚠️  发现问题:
  - 建议启用WAL模式以支持并发访问
```

#### 步骤2：备份数据库

```bash
# 创建数据库备份
uv run python app/cli.py db backup

# 或指定备份路径
uv run python app/cli.py db backup --backup-path ./backup/db_backup.db
```

#### 步骤3：修复数据库问题

```bash
# 自动修复常见问题
uv run python app/cli.py db fix
```

修复操作包括：

- 启用WAL模式
- 启用外键约束
- 执行WAL检查点
- 清理数据库碎片（VACUUM）

#### 步骤4：验证修复结果

```bash
# 再次检查数据库健康状态
uv run python app/cli.py db health
```

### 手动修复方法

如果自动修复失败，可以尝试手动修复：

#### 1. 直接操作SQLite数据库

```bash
# 进入数据库目录
cd data/db

# 使用sqlite3命令行工具
sqlite3 invoices.db
```

在SQLite命令行中执行：

```sql
-- 检查当前模式
PRAGMA journal_mode;

-- 启用WAL模式
PRAGMA journal_mode=WAL;

-- 启用外键约束
PRAGMA foreign_keys=ON;

-- 设置忙等待超时
PRAGMA busy_timeout=30000;

-- 执行检查点操作
PRAGMA wal_checkpoint(TRUNCATE);

-- 检查数据库完整性
PRAGMA integrity_check;

-- 退出
.quit
```

#### 2. 强制解锁数据库

```bash
# 停止所有相关进程
pkill -f "uvicorn.*main:app"
pkill -f "python.*main.py"

# 等待几秒钟
sleep 5

# 检查是否还有进程占用数据库文件
lsof data/db/invoices.db

# 如果有进程占用，强制终止
sudo kill -9 <PID>
```

#### 3. 重建数据库索引

```bash
# 进入数据库
sqlite3 data/db/invoices.db
```

```sql
-- 重建所有索引
REINDEX;

-- 分析数据库统计信息
ANALYZE;

-- 退出
.quit
```

### 预防措施

#### 1. 配置优化

确保 `.env` 文件包含正确的数据库配置：

```env
# 数据库配置
DATABASE__URL=sqlite:///./data/db/invoices.db
DATABASE__ECHO=false
DATABASE__POOL_SIZE=5
DATABASE__MAX_OVERFLOW=10
DATABASE__POOL_TIMEOUT=30
DATABASE__POOL_RECYCLE=3600
```

#### 2. 代码最佳实践

- 使用上下文管理器（`with Session(engine) as session:`）
- 避免长时间持有数据库连接
- 在异步操作中使用独立的数据库会话
- 实现重试机制处理临时锁定

#### 3. 监控和维护

```bash
# 定期检查数据库健康状态
*/30 * * * * cd /path/to/project && uv run python app/cli.py db health

# 每日备份数据库
0 2 * * * cd /path/to/project && uv run python app/cli.py db backup

# 每周执行数据库维护
0 3 * * 0 cd /path/to/project && uv run python app/cli.py db fix
```

## 高级故障排除

### 1. 数据库文件损坏

如果数据库完整性检查失败：

```bash
# 尝试修复
sqlite3 data/db/invoices.db ".recover" | sqlite3 data/db/invoices_recovered.db

# 备份原文件
mv data/db/invoices.db data/db/invoices_corrupted.db

# 使用修复后的文件
mv data/db/invoices_recovered.db data/db/invoices.db

# 重新初始化数据库结构
uv run python app/cli.py db upgrade
```

### 2. 磁盘空间不足

```bash
# 检查磁盘空间
df -h

# 清理WAL文件
sqlite3 data/db/invoices.db "PRAGMA wal_checkpoint(TRUNCATE);"

# 压缩数据库
sqlite3 data/db/invoices.db "VACUUM;"
```

### 3. 权限问题

```bash
# 检查文件权限
ls -la data/db/

# 修复权限
chmod 664 data/db/invoices.db*
chown $USER:$USER data/db/invoices.db*
```

## 性能优化建议

### 1. WAL模式配置

WAL（Write-Ahead Logging）模式允许并发读写：

```sql
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
PRAGMA cache_size=10000;
PRAGMA temp_store=memory;
PRAGMA mmap_size=268435456; -- 256MB
```

### 2. 连接池优化

根据应用负载调整连接池参数：

```python
# 高并发场景
pool_size=10
max_overflow=20
pool_timeout=60

# 低并发场景
pool_size=3
max_overflow=5
pool_timeout=30
```

### 3. 查询优化

- 为频繁查询的字段添加索引
- 使用批量操作减少事务次数
- 避免在事务中执行耗时操作

## 联系支持

如果问题仍然存在，请提供以下信息：

1. 数据库健康检查报告
2. 应用日志文件
3. 系统环境信息
4. 错误复现步骤

```bash
# 收集诊断信息
uv run python app/cli.py db health > db_health_report.txt
tail -n 100 logs/app.log > app_logs.txt
uname -a > system_info.txt
```
