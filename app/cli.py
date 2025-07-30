#!/usr/bin/env python3
"""
开发工具脚本
提供项目开发、测试、部署等常用命令
"""
import subprocess
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

app = typer.Typer(help="发票审计系统开发工具")
console = Console()

@app.command()
def setup(
    dev: bool = typer.Option(False, "--dev", help="安装开发依赖")
):
    """初始化项目环境"""
    console.print("[bold blue]🚀 初始化项目环境...[/bold blue]")
    
    # 检查uv是否安装
    try:
        subprocess.run(["uv", "--version"], check=True, capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        console.print("[red]❌ uv未安装，请先安装uv包管理器[/red]")
        console.print("安装命令: curl -LsSf https://astral.sh/uv/install.sh | sh")
        sys.exit(1)
    
    # 创建虚拟环境
    console.print("📦 创建虚拟环境...")
    subprocess.run(["uv", "venv"], check=True)
    
    # 安装依赖
    console.print("📥 安装项目依赖...")
    if dev:
        subprocess.run(["uv", "sync", "--dev"], check=True)
    else:
        subprocess.run(["uv", "sync"], check=True)
    
    # 创建必要目录
    dirs = ["data/db", "data/minio", "data/redis", "logs", "tests"]
    for dir_path in dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
    
    # 复制环境配置
    env_example = Path(".env.example")  
    env_file = Path(".env")
    if env_example.exists() and not env_file.exists():
        import shutil
        shutil.copy(env_example, env_file)
        console.print("📋 已创建.env配置文件")
    
    console.print("[green]✅ 项目环境初始化完成！[/green]")


@app.command()
def dev(
    reload: bool = typer.Option(True, help="启用热重载"),
    port: int = typer.Option(8000, help="服务端口"),
    host: str = typer.Option("0.0.0.0", help="服务地址")
):
    """启动开发服务器"""
    console.print(f"[bold blue]🔧 启动开发服务器 http://{host}:{port}[/bold blue]")
    
    cmd = [
        "uv", "run", "uvicorn", "app.main:app",
        f"--host={host}",
        f"--port={port}",
    ]
    
    if reload:
        cmd.append("--reload")
    
    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        console.print("\n[yellow]👋 开发服务器已停止[/yellow]")


@app.command()
def test(
    coverage: bool = typer.Option(True, help="生成覆盖率报告"),
    verbose: bool = typer.Option(False, "-v", help="详细输出")
):
    """运行测试"""
    console.print("[bold blue]🧪 运行测试...[/bold blue]")
    
    cmd = ["uv", "run", "pytest"]
    
    if verbose:
        cmd.append("-v")
    
    if coverage:
        cmd.extend(["--cov=app", "--cov-report=term-missing", "--cov-report=html"])
    
    result = subprocess.run(cmd)
    
    if result.returncode == 0:
        console.print("[green]✅ 所有测试通过！[/green]")
        if coverage:
            console.print("📊 覆盖率报告已生成: htmlcov/index.html")
    else:
        console.print("[red]❌ 测试失败[/red]")
        sys.exit(1)


@app.command()
def lint():
    """代码质量检查"""
    console.print("[bold blue]🔍 代码质量检查...[/bold blue]")
    
    checks = [
        ("Black格式化", ["uv", "run", "black", "--check", "app", "tests"]),
        ("isort导入排序", ["uv", "run", "isort", "--check-only", "app", "tests"]),
        ("Flake8代码规范", ["uv", "run", "flake8", "app", "tests"]),
        ("MyPy类型检查", ["uv", "run", "mypy", "app"]),
    ]
    
    results = []
    for name, cmd in checks:
        console.print(f"运行 {name}...")
        result = subprocess.run(cmd, capture_output=True, text=True)
        results.append((name, result.returncode == 0, result.stdout, result.stderr))
    
    # 显示结果表格
    table = Table(title="代码质量检查结果")
    table.add_column("检查项", style="cyan")
    table.add_column("状态", justify="center")
    table.add_column("详情")
    
    all_passed = True
    for name, passed, stdout, stderr in results:
        status = "[green]✅ 通过[/green]" if passed else "[red]❌ 失败[/red]"
        details = stderr if stderr else stdout
        table.add_row(name, status, details[:100] + "..." if len(details) > 100 else details)
        if not passed:
            all_passed = False
    
    console.print(table)
    
    if not all_passed:
        console.print("\n[yellow]💡 运行 'uv run dev format' 自动修复格式问题[/yellow]")
        sys.exit(1)


@app.command()
def format():
    """自动格式化代码"""
    console.print("[bold blue]🎨 格式化代码...[/bold blue]")
    
    # Black格式化
    console.print("运行 Black...")
    subprocess.run(["uv", "run", "black", "app", "tests"], check=True)
    
    # isort排序导入
    console.print("运行 isort...")
    subprocess.run(["uv", "run", "isort", "app", "tests"], check=True)
    
    console.print("[green]✅ 代码格式化完成！[/green]")


@app.command()
def db(
    action: str = typer.Argument(help="数据库操作: init|migrate|upgrade|downgrade|health|fix|backup"),
    message: Optional[str] = typer.Option(None, "-m", help="迁移消息"),
    backup_path: Optional[str] = typer.Option(None, "--backup-path", help="备份文件路径")
):
    """数据库管理"""
    console.print(f"[bold blue]🗄️ 数据库操作: {action}[/bold blue]")
    
    if action == "init":
        subprocess.run(["uv", "run", "alembic", "init", "migrations"], check=True)
        console.print("[green]✅ 数据库初始化完成[/green]")
    
    elif action == "migrate":
        if not message:
            message = typer.prompt("请输入迁移描述")
        subprocess.run(["uv", "run", "alembic", "revision", "--autogenerate", "-m", message], check=True)
        console.print("[green]✅ 迁移文件已生成[/green]")
    
    elif action == "upgrade":
        subprocess.run(["uv", "run", "alembic", "upgrade", "head"], check=True)
        console.print("[green]✅ 数据库升级完成[/green]")
    
    elif action == "downgrade":
        revision = typer.prompt("请输入要回退到的版本(或 -1 表示上一版本)")
        subprocess.run(["uv", "run", "alembic", "downgrade", revision], check=True)
        console.print("[green]✅ 数据库回退完成[/green]")
    
    elif action == "health":
        try:
            from app.db_health import DatabaseHealthChecker
        except ImportError:
            # 尝试其他导入路径
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from app.db_health import DatabaseHealthChecker
        
        checker = DatabaseHealthChecker()
        health_report = checker.check_database_health()
        
        console.print("\n[bold]📊 数据库健康报告:[/bold]")
        for key, value in health_report.items():
            if key != "recommendations":
                if isinstance(value, bool):
                    status = "[green]✅[/green]" if value else "[red]❌[/red]"
                    console.print(f"  {key}: {status} {value}")
                else:
                    console.print(f"  {key}: {value}")
        
        if health_report["recommendations"]:
            console.print("\n[bold yellow]⚠️  发现问题:[/bold yellow]")
            for rec in health_report["recommendations"]:
                console.print(f"  [yellow]- {rec}[/yellow]")
        else:
            console.print("\n[green]✅ 数据库健康状态良好[/green]")
    
    elif action == "fix":
        try:
            from app.db_health import DatabaseHealthChecker
        except ImportError:
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from app.db_health import DatabaseHealthChecker
        
        checker = DatabaseHealthChecker()
        
        console.print("[bold blue]🔧 开始修复数据库问题...[/bold blue]")
        fix_results = checker.fix_database_issues()
        
        console.print("\n[bold]✅ 修复结果:[/bold]")
        for key, value in fix_results.items():
            status = "[green]成功[/green]" if value else "[red]失败[/red]"
            console.print(f"  {key}: {status}")
    
    elif action == "backup":
        try:
            from app.db_health import DatabaseHealthChecker
        except ImportError:
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from app.db_health import DatabaseHealthChecker
        
        checker = DatabaseHealthChecker()
        
        try:
            backup_file = checker.backup_database(backup_path)
            console.print(f"[green]✅ 数据库备份完成: {backup_file}[/green]")
        except Exception as e:
            console.print(f"[red]❌ 数据库备份失败: {e}[/red]")
            sys.exit(1)
    
    else:
        console.print(f"[red]❌ 未知操作: {action}[/red]")
        console.print("[yellow]可用操作: init, migrate, upgrade, downgrade, health, fix, backup[/yellow]")
        sys.exit(1)


@app.command()
def docker(
    action: str = typer.Argument(help="Docker操作: build|up|down|logs"),
    service: Optional[str] = typer.Option(None, help="指定服务名"),
    follow: bool = typer.Option(False, "-f", help="跟踪日志")
):
    """Docker容器管理"""
    console.print(f"[bold blue]🐳 Docker操作: {action}[/bold blue]")
    
    if action == "build":
        cmd = ["docker-compose", "build"]
        if service:
            cmd.append(service)
        subprocess.run(cmd, check=True)
        
    elif action == "up":
        cmd = ["docker-compose", "up", "-d"]
        if service:
            cmd.append(service)
        subprocess.run(cmd, check=True)
        
    elif action == "down":
        subprocess.run(["docker-compose", "down"], check=True)
        
    elif action == "logs":
        cmd = ["docker-compose", "logs"]
        if follow:
            cmd.append("-f")
        if service:
            cmd.append(service)
        subprocess.run(cmd, check=True)
        
    else:
        console.print(f"[red]❌ 未知操作: {action}[/red]")
        sys.exit(1)


@app.command()
def info():
    """显示项目信息"""
    panel = Panel.fit(
        """[bold blue]发票审计系统 v1.0.0[/bold blue]

📋 功能特性:
• 智能OCR发票识别
• 自定义审计规则引擎  
• 交互式问答分析
• Docker容器化部署

🛠️ 技术栈:
• Backend: FastAPI + SQLModel
• Frontend: Vue3 + Naive UI
• Storage: MinIO + SQLite
• AI: Qwen3-32B + 通义千问

📁 项目结构:
• app/          后端源码
• frontend/     前端源码  
• tests/        测试用例
• data/         数据存储
• docs/         项目文档
        """,
        title="项目信息",
        border_style="blue"
    )
    console.print(panel)


if __name__ == "__main__":
    app()