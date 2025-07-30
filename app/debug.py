"""
调试工具和中间件
提供开发和生产环境的调试支持
"""
import time
import traceback
from typing import Callable, Any, Dict, Optional
from functools import wraps
from contextlib import contextmanager

from fastapi import Request, Response, HTTPException
from fastapi.middleware.base import BaseHTTPMiddleware
from starlette.middleware.base import RequestResponseEndpoint
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.traceback import install as install_rich_traceback

from .logging_config import get_logger, performance_log, audit_log
from .config import settings

# 安装Rich traceback（仅开发环境）
if settings.debug:
    install_rich_traceback(show_locals=True)

logger = get_logger("debug")
console = Console()


class DebugMiddleware(BaseHTTPMiddleware):
    """调试中间件 - 记录请求响应信息"""
    
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        start_time = time.time()
        
        # 记录请求信息
        if settings.debug:
            await self._log_request(request)
        
        try:
            response = await call_next(request)
            
            # 计算处理时间
            process_time = (time.time() - start_time) * 1000
            
            # 添加性能头
            response.headers["X-Process-Time"] = f"{process_time:.2f}ms"
            
            # 记录响应信息
            if settings.debug:
                self._log_response(response, process_time)
            
            # 记录性能日志
            performance_log(
                endpoint=str(request.url.path),
                duration=process_time,
                message=f"{request.method} {request.url.path} -> {response.status_code}",
                method=request.method,
                status_code=response.status_code,
                client_ip=request.client.host if request.client else "unknown"
            )
            
            return response
            
        except Exception as e:
            process_time = (time.time() - start_time) * 1000
            
            # 记录错误
            logger.error(
                f"请求处理异常: {request.method} {request.url.path}",
                exc_info=True,
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "process_time": process_time,
                    "client_ip": request.client.host if request.client else "unknown"
                }
            )
            
            raise e
    
    async def _log_request(self, request: Request):
        """记录请求详情"""
        headers = dict(request.headers)
        # 隐藏敏感信息
        if "authorization" in headers:
            headers["authorization"] = "***"
        
        logger.debug(
            f"收到请求: {request.method} {request.url.path}",
            extra={
                "method": request.method,
                "url": str(request.url),
                "headers": headers,
                "query_params": dict(request.query_params),
                "client_ip": request.client.host if request.client else "unknown"
            }
        )
    
    def _log_response(self, response: Response, process_time: float):
        """记录响应详情"""
        logger.debug(
            f"响应发送: {response.status_code} ({process_time:.2f}ms)",
            extra={
                "status_code": response.status_code,
                "process_time": process_time,
                "headers": dict(response.headers)
            }
        )


class ErrorTrackingMiddleware(BaseHTTPMiddleware):
    """错误追踪中间件"""
    
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        try:
            return await call_next(request)
        except HTTPException:
            # HTTP异常直接抛出
            raise
        except Exception as e:
            # 记录未处理的异常
            error_id = self._generate_error_id()
            logger.error(
                f"未处理的异常 [{error_id}]: {str(e)}",
                exc_info=True,
                extra={
                    "error_id": error_id,
                    "request_path": request.url.path,
                    "request_method": request.method,
                    "client_ip": request.client.host if request.client else "unknown"
                }
            )
            
            # 在开发环境显示详细错误
            if settings.debug:
                raise e
            else:
                # 生产环境返回通用错误
                raise HTTPException(
                    status_code=500,
                    detail=f"Internal server error. Error ID: {error_id}"
                )
    
    def _generate_error_id(self) -> str:
        """生成错误ID"""
        import uuid
        return str(uuid.uuid4())[:8]


def debug_function(func_name: Optional[str] = None):
    """函数调试装饰器"""
    def decorator(func: Callable) -> Callable:
        name = func_name or f"{func.__module__}.{func.__name__}"
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            logger.debug(f"调用函数: {name}", extra={"args": len(args), "kwargs": list(kwargs.keys())})
            
            try:
                result = await func(*args, **kwargs)
                duration = (time.time() - start_time) * 1000
                logger.debug(f"函数完成: {name} ({duration:.2f}ms)")
                return result
            except Exception as e:
                duration = (time.time() - start_time) * 1000
                logger.error(f"函数异常: {name} ({duration:.2f}ms) - {str(e)}", exc_info=True)
                raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            logger.debug(f"调用函数: {name}", extra={"args": len(args), "kwargs": list(kwargs.keys())})
            
            try:
                result = func(*args, **kwargs)
                duration = (time.time() - start_time) * 1000
                logger.debug(f"函数完成: {name} ({duration:.2f}ms)")
                return result
            except Exception as e:
                duration = (time.time() - start_time) * 1000
                logger.error(f"函数异常: {name} ({duration:.2f}ms) - {str(e)}", exc_info=True)
                raise
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    
    return decorator


@contextmanager
def debug_timer(operation_name: str, log_result: bool = True):
    """计时上下文管理器"""
    start_time = time.time()
    logger.debug(f"开始操作: {operation_name}")
    
    try:
        yield
        duration = (time.time() - start_time) * 1000
        if log_result:
            logger.debug(f"操作完成: {operation_name} ({duration:.2f}ms)")
    except Exception as e:
        duration = (time.time() - start_time) * 1000
        logger.error(f"操作失败: {operation_name} ({duration:.2f}ms) - {str(e)}")
        raise


class SystemMonitor:
    """系统监控工具"""
    
    @staticmethod
    def get_system_info() -> Dict[str, Any]:
        """获取系统信息"""
        import psutil
        import sys
        
        return {
            "python_version": sys.version,
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory": {
                "total": psutil.virtual_memory().total,
                "available": psutil.virtual_memory().available,
                "percent": psutil.virtual_memory().percent
            },
            "disk": {
                "total": psutil.disk_usage('/').total,
                "free": psutil.disk_usage('/').free,
                "percent": psutil.disk_usage('/').percent
            }
        }
    
    @staticmethod
    def print_system_status():
        """打印系统状态"""
        if not settings.debug:
            return
        
        try:
            info = SystemMonitor.get_system_info()
            
            table = Table(title="系统状态")
            table.add_column("指标", style="cyan")
            table.add_column("值", style="green")
            
            table.add_row("Python版本", info["python_version"].split()[0])
            table.add_row("CPU使用率", f"{info['cpu_percent']:.1f}%")
            table.add_row("内存使用率", f"{info['memory']['percent']:.1f}%")
            table.add_row("磁盘使用率", f"{info['disk']['percent']:.1f}%")
            
            console.print(table)
            
        except Exception as e:
            logger.warning(f"获取系统信息失败: {e}")


def audit_operation(operation: str, user_id: Optional[str] = None):
    """审计操作装饰器"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                result = await func(*args, **kwargs)
                audit_log(
                    action=operation,
                    message=f"操作成功: {operation}",
                    user_id=user_id,
                    function=func.__name__
                )
                return result
            except Exception as e:
                audit_log(
                    action=operation,
                    message=f"操作失败: {operation} - {str(e)}",
                    user_id=user_id,
                    function=func.__name__,
                    error=str(e)
                )
                raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                result = func(*args, **kwargs)
                audit_log(
                    action=operation,
                    message=f"操作成功: {operation}",
                    user_id=user_id,
                    function=func.__name__
                )
                return result
            except Exception as e:
                audit_log(
                    action=operation,
                    message=f"操作失败: {operation} - {str(e)}",
                    user_id=user_id,
                    function=func.__name__,
                    error=str(e)
                )
                raise
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    
    return decorator


# 导入asyncio用于装饰器判断
import asyncio