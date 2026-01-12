import requests
import json
import logging
from app01 import models
from django.conf import settings

# Logger config
logger = logging.getLogger(__name__)


def get_business_gateway(business_type):
    """
    根据业务类型获取对应的业务网关
    
    Args:
        business_type (str): 业务类型
        
    Returns:
        str: 业务网关，如果未找到返回None
    """
    try:
        # 查找该业务类型对应的IPv6配置
        ipv6_config = models.IPv6Config.objects.filter(business_type=business_type).first()
        if ipv6_config:
            return ipv6_config.gateway
        return None
    except Exception as e:
        logger.error(f"获取业务网关失败: {e}")
        return None


def send_acl_rule_to_api(source_business_type, target_business_type, action):
    """
    发送ACL规则到外部API
    
    Args:
        source_business_type (str): 业务类型
        target_business_type (str): 被访问业务类型
        action (str): 操作类型 ('add' 或 'delete')
        
    Returns:
        dict: 包含发送结果的字典 {success: bool, message: str}
    """
    try:
        # 获取业务类型对应的网关
        source_gateway = get_business_gateway(source_business_type)
        target_gateway = get_business_gateway(target_business_type)
        
        # 检查是否都能找到对应的网关
        if not source_gateway:
            return {
                'success': False,
                'message': f'未找到业务类型 {dict(models.BUSINESS_TYPE_CHOICES).get(source_business_type)} 对应的业务网关'
            }
        
        if not target_gateway:
            return {
                'success': False,
                'message': f'未找到被访问业务类型 {dict(models.BUSINESS_TYPE_CHOICES).get(target_business_type)} 对应的业务网关'
            }
        
        # Use default callback URL
        callback_url = getattr(settings, 'ACL_CALLBACK_URL', 'http://localhost:8080/api/acl/callback/')
        
        # Get API URL from settings
        acl_api_url = getattr(settings, 'ACL_API_URL', 'http://localhost:3003/webhook/acl')
        
        # Build payload
        payload = {
            'source_business_type': source_business_type,
            'source_gateway': source_gateway,
            'target_business_type': target_business_type,
            'target_gateway': target_gateway,
            'status': action,
            'callback_url': callback_url
        }
        
        logger.info(f"Sending ACL rule to API: {payload}")
        print(f"DEBUG ACL API URL: {acl_api_url}")
        print(f"DEBUG ACL API Payload: {payload}")
        
        # Send HTTP request
        headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'IPv6-Management-System/1.0'
        }
        
        response = requests.post(
            acl_api_url,
            json=payload,
            headers=headers,
            timeout=30
        )
        
        print(f"DEBUG ACL API响应: HTTP状态码={response.status_code}")
        print(f"DEBUG ACL API响应: 原始响应文本={response.text}")
        
        # 解析响应
        try:
            response_data = response.json()
            print(f"DEBUG ACL API响应: JSON解析成功={response_data}")
        except json.JSONDecodeError:
            response_data = {"raw_response": response.text}
            print(f"DEBUG ACL API响应: JSON解析失败，使用原始文本")
        
        # 检查HTTP状态码 - 只要是200就认为发送成功（异步处理模式）
        api_success = (response.status_code == 200)
        print(f"DEBUG ACL API处理: api_success={api_success}")
        
        if api_success:
            # HTTP 200表示API接受了请求，返回接口的实际消息
            message = response_data.get('message', 'ACL规则已提交')
            result = {
                'success': True,
                'message': message
            }
            print(f"DEBUG ACL API最终返回: {result}")
            return result
        else:
            result = {
                'success': False,
                'message': f'API调用失败，HTTP状态码: {response.status_code}'
            }
            print(f"DEBUG ACL API最终返回: {result}")
            return result
            
    except requests.exceptions.Timeout:
        result = {
            'success': False,
            'message': 'API调用超时，请检查网络连接'
        }
        print(f"DEBUG ACL API异常: 超时，返回 {result}")
        return result
    except requests.exceptions.ConnectionError:
        result = {
            'success': False,
            'message': 'API连接失败，请检查服务器状态'
        }
        print(f"DEBUG ACL API异常: 连接错误，返回 {result}")
        return result
    except Exception as e:
        logger.error(f"ACL API调用异常: {e}")
        result = {
            'success': False,
            'message': f'系统错误: {str(e)}'
        }
        print(f"DEBUG ACL API异常: 系统错误，返回 {result}")
        return result


def add_acl_rule(source_business_type, target_business_type):
    """
    添加ACL规则
    
    Args:
        source_business_type (str): 业务类型
        target_business_type (str): 被访问业务类型
        
    Returns:
        dict: 发送结果
    """
    return send_acl_rule_to_api(source_business_type, target_business_type, 'add')


def delete_acl_rule(source_business_type, target_business_type):
    """
    删除ACL规则
    
    Args:
        source_business_type (str): 业务类型
        target_business_type (str): 被访问业务类型
        
    Returns:
        dict: 发送结果
    """
    return send_acl_rule_to_api(source_business_type, target_business_type, 'delete')
