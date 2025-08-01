/**
 * 文件工具函数
 */

/**
 * 将MinIO内部URL转换为前端可访问的URL
 * @param {string} url - MinIO内部URL，格式如: http://minio:9000/invoices/file.pdf
 * @returns {string} - 转换后的URL，格式如: /minio/invoices/file.pdf
 */
export function convertMinioUrl(url) {
  if (!url) return url;
  
  // 将Docker内部的minio服务地址转换为nginx代理地址
  return url.replace('http://minio:9000', '/minio');
}

/**
 * 检查是否为MinIO URL
 * @param {string} url - 要检查的URL
 * @returns {boolean} - 是否为MinIO URL
 */
export function isMinioUrl(url) {
  return url && url.startsWith('http://minio:9000');
}