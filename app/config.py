"""
配置管理系统
支持多环境配置、动态参数调整和配置验证
"""
import os
import json
from pathlib import Path
from typing import Dict, Any, Optional, List, Union
from enum import Enum

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator


class Environment(str, Enum):
    """环境类型"""
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"


class LogLevel(str, Enum):
    """日志级别"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class DatabaseSettings(BaseSettings):
    """数据库配置"""
    url: str = Field(default="sqlite:///./data/db/invoices.db", description="数据库连接URL")
    echo: bool = Field(default=False, description="是否打印SQL语句")
    pool_size: int = Field(default=5, description="连接池大小")
    max_overflow: int = Field(default=10, description="连接池最大溢出")
    pool_timeout: int = Field(default=30, description="连接池超时时间")
    pool_recycle: int = Field(default=3600, description="连接回收时间(秒)")
    
    @field_validator('url')
    @classmethod
    def validate_database_url(cls, v):
        if not v:
            raise ValueError("数据库URL不能为空")
        return v


class MinIOSettings(BaseSettings):
    """MinIO对象存储配置"""
    endpoint: str = Field(default="localhost:9000", description="MinIO服务地址")
    access_key: str = Field(default="admin", description="访问密钥")
    secret_key: str = Field(default="admin123456", description="秘密密钥")
    bucket: str = Field(default="invoices", description="存储桶名称")
    secure: bool = Field(default=False, description="是否使用HTTPS")
    region: str = Field(default="us-east-1", description="区域")
    
    @field_validator('endpoint')
    @classmethod
    def validate_endpoint(cls, v):
        if not v:
            raise ValueError("MinIO endpoint不能为空")
        return v


class LLMSettings(BaseSettings):
    """大语言模型配置"""
    base_url: str = Field(default="https://api.openai.com/v1", description="LLM服务基础地址")
    api_key: str = Field(default="", description="API密钥")
    timeout: int = Field(default=60, description="请求超时时间(秒)")
    max_retries: int = Field(default=3, description="最大重试次数")
    temperature: float = Field(default=0.1, description="生成温度", ge=0.0, le=2.0)
    max_tokens: int = Field(default=2000, description="最大生成token数", gt=0)
    
    # 模型配置
    vision_model: str = Field(default="gpt-4-vision-preview", description="视觉模型名称")
    text_model: str = Field(default="gpt-4", description="文本模型名称")
    embedding_model: str = Field(default="text-embedding-ada-002", description="向量化模型名称")
    
    @field_validator('base_url')
    @classmethod
    def validate_urls(cls, v):
        if not v.startswith(('http://', 'https://')):
            raise ValueError("模型服务URL必须以http://或https://开头")
        return v
    
    @field_validator('api_key')
    @classmethod
    def validate_api_key(cls, v):
        if not v and not os.getenv('LLM__API_KEY'):
            import warnings
            warnings.warn("未设置LLM API密钥，模型服务可能无法正常工作")
        return v


class RedisSettings(BaseSettings):
    """Redis配置"""
    url: str = Field(default="redis://localhost:6379/0", description="Redis连接URL")
    password: Optional[str] = Field(default=None, description="Redis密码")
    db: int = Field(default=0, description="Redis数据库编号", ge=0, le=15)
    timeout: int = Field(default=5, description="连接超时时间")
    max_connections: int = Field(default=20, description="最大连接数")


class FileUploadSettings(BaseSettings):
    """文件上传配置"""
    max_file_size: int = Field(default=50*1024*1024, description="最大文件大小(字节)")
    max_files_per_batch: int = Field(default=20, description="单次上传最大文件数")
    allowed_extensions: List[str] = Field(
        default=["pdf", "jpg", "jpeg", "png", "bmp", "tiff"], 
        description="允许的文件扩展名"
    )
    temp_dir: str = Field(default="./temp", description="临时文件目录")
    
    @field_validator('max_file_size')
    @classmethod
    def validate_file_size(cls, v):
        if v <= 0:
            raise ValueError("文件大小必须大于0")
        if v > 1024*1024*1024:  # 1GB
            raise ValueError("文件大小不能超过1GB")
        return v


class AuditSettings(BaseSettings):
    """审计配置"""
    max_invoices_per_set: int = Field(default=1000, description="单个发票集最大发票数")
    consecutive_number_threshold: int = Field(default=5, description="连号检测阈值")
    amount_anomaly_factor: float = Field(default=3.0, description="金额异常检测因子")
    same_day_merchant_threshold: int = Field(default=2, description="同日同商户阈值")
    
    @field_validator('amount_anomaly_factor')
    @classmethod
    def validate_anomaly_factor(cls, v):
        if v <= 0:
            raise ValueError("异常检测因子必须大于0")
        return v


class SecuritySettings(BaseSettings):
    """安全配置"""
    secret_key: str = Field(default="your-secret-key-change-in-production", description="应用密钥")
    access_token_expire_minutes: int = Field(default=30, description="访问令牌过期时间(分钟)")
    algorithm: str = Field(default="HS256", description="JWT算法")
    bcrypt_rounds: int = Field(default=12, description="密码哈希轮数")
    
    @field_validator('secret_key')
    @classmethod
    def validate_secret_key(cls, v):
        if len(v) < 32:
            raise ValueError("密钥长度必须至少32个字符")
        return v


class Settings(BaseSettings):
    """主配置类"""
    
    # 基础配置
    app_name: str = Field(default="发票OCR审计系统", description="应用名称")
    version: str = Field(default="1.0.0", description="应用版本")
    environment: Environment = Field(default=Environment.DEVELOPMENT, description="运行环境")
    debug: bool = Field(default=True, description="调试模式")
    log_level: LogLevel = Field(default=LogLevel.INFO, description="日志级别")
    
    # API配置
    host: str = Field(default="0.0.0.0", description="服务监听地址")
    port: int = Field(default=8000, description="服务端口", gt=0, le=65535)
    workers: int = Field(default=1, description="工作进程数", gt=0)
    reload: bool = Field(default=True, description="自动重载")
    
    # 子配置
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    minio: MinIOSettings = Field(default_factory=MinIOSettings)  
    llm: LLMSettings = Field(default_factory=LLMSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    upload: FileUploadSettings = Field(default_factory=FileUploadSettings)
    audit: AuditSettings = Field(default_factory=AuditSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    
    # 监控配置（可选）
    grafana_password: str = Field(default="admin123", description="Grafana密码")
    
    # 功能开关
    enable_audit: bool = Field(default=True, description="启用审计功能")
    enable_qa: bool = Field(default=True, description="启用问答功能")
    enable_metrics: bool = Field(default=False, description="启用指标收集")
    enable_profiling: bool = Field(default=False, description="启用性能分析")
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        case_sensitive=False
    )
    
    @field_validator('environment', mode='before')
    @classmethod
    def validate_environment(cls, v):
        if isinstance(v, str):
            return Environment(v.lower())
        return v
    
    @field_validator('debug')
    @classmethod
    def set_debug_based_on_env(cls, v, info):
        values = info.data if info.data else {}
        env = values.get('environment', Environment.DEVELOPMENT)
        if env == Environment.PRODUCTION:
            return False
        return v
    
    def is_development(self) -> bool:
        """是否为开发环境"""
        return self.environment == Environment.DEVELOPMENT
    
    def is_production(self) -> bool:
        """是否为生产环境"""
        return self.environment == Environment.PRODUCTION
    
    def is_testing(self) -> bool:
        """是否为测试环境"""
        return self.environment == Environment.TESTING


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_file: Optional[str] = None):
        self.config_file = config_file or "config.json"
        self._settings: Optional[Settings] = None
        self._dynamic_configs: Dict[str, Any] = {}
    
    def load_settings(self, reload: bool = False) -> Settings:
        """加载配置"""
        if self._settings is None or reload:
            # 加载动态配置
            self._load_dynamic_configs()
            
            # 创建设置实例
            self._settings = Settings(**self._dynamic_configs)
            
            # 验证配置
            self._validate_settings(self._settings)
        
        return self._settings
    
    def _load_dynamic_configs(self):
        """加载动态配置文件"""
        config_path = Path(self.config_file)
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    self._dynamic_configs = json.load(f)
            except Exception as e:
                print(f"警告: 加载配置文件失败 {e}")
                self._dynamic_configs = {}
        else:
            self._dynamic_configs = {}
    
    def save_dynamic_config(self, key: str, value: Any):
        """保存动态配置"""
        self._dynamic_configs[key] = value
        
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self._dynamic_configs, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存配置失败: {e}")
    
    def get_dynamic_config(self, key: str, default: Any = None) -> Any:
        """获取动态配置"""
        return self._dynamic_configs.get(key, default)
    
    def _validate_settings(self, settings: Settings):
        """验证配置有效性"""
        errors = []
        
        # 验证端口冲突
        used_ports = [settings.port]
        if settings.port in used_ports[1:]:
            errors.append("端口配置冲突")
        
        # 验证目录权限
        for dir_path in [Path("data"), Path("logs"), Path(settings.upload.temp_dir)]:
            try:
                dir_path.mkdir(parents=True, exist_ok=True)
            except PermissionError:
                errors.append(f"无法创建目录: {dir_path}")
        
        # 验证模型服务连接（可选）
        if settings.debug:
            # 开发环境下检查服务可用性
            pass
        
        if errors:
            raise ValueError(f"配置验证失败: {'; '.join(errors)}")
    
    def reload_settings(self) -> Settings:
        """重新加载配置"""
        return self.load_settings(reload=True)
    
    def export_config(self, include_sensitive: bool = False) -> Dict[str, Any]:
        """导出配置"""
        if not self._settings:
            return {}
        
        config_dict = self._settings.dict()
        
        if not include_sensitive:
            # 移除敏感信息
            sensitive_keys = ['secret_key', 'password', 'access_key', 'secret_key']
            self._remove_sensitive_keys(config_dict, sensitive_keys)
        
        return config_dict
    
    def _remove_sensitive_keys(self, data: Dict[str, Any], sensitive_keys: List[str]):
        """递归移除敏感键"""
        for key in list(data.keys()):
            if any(sensitive in key.lower() for sensitive in sensitive_keys):
                data[key] = "***"
            elif isinstance(data[key], dict):
                self._remove_sensitive_keys(data[key], sensitive_keys)


# 全局配置管理器
config_manager = ConfigManager()

# 全局配置实例
settings = config_manager.load_settings()

# 便捷函数
def get_settings() -> Settings:
    """获取配置实例"""
    return settings

def reload_settings() -> Settings:
    """重新加载配置"""
    global settings
    settings = config_manager.reload_settings()
    return settings