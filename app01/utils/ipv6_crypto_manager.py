"""
IPv6加密算法统一管理模块
提供统一的接口来管理和切换不同的加密算法（AES-FF1 和 SM4-FPE）
"""

import os
from typing import Literal

# 加密算法类型
CryptoAlgorithm = Literal['AES-FF1', 'SM4-FPE']

# 默认加密算法
DEFAULT_ALGORITHM: CryptoAlgorithm = 'AES-FF1'


def _get_algorithm_from_settings():
    """从Django settings中读取加密算法配置"""
    try:
        from django.conf import settings
        return getattr(settings, 'IPV6_CRYPTO_ALGORITHM', None)
    except (ImportError, Exception):
        return None


# 读取配置的优先级: Django settings > 环境变量 > 默认值
CRYPTO_ALGORITHM = (
    _get_algorithm_from_settings() or 
    os.environ.get('IPV6_CRYPTO_ALGORITHM') or 
    DEFAULT_ALGORITHM
).upper()

# 确保算法名称有效
if CRYPTO_ALGORITHM not in ['AES-FF1', 'SM4-FPE']:
    print(f"警告: 无效的加密算法 '{CRYPTO_ALGORITHM}'，使用默认算法 {DEFAULT_ALGORITHM}")
    CRYPTO_ALGORITHM = DEFAULT_ALGORITHM


class CryptoManager:
    """
    加密算法管理器
    统一管理不同的加密算法，提供一致的接口
    """
    
    def __init__(self, algorithm: CryptoAlgorithm = None):
        """
        初始化加密管理器
        
        Args:
            algorithm: 指定使用的加密算法，如果为None则使用默认配置
        """
        self.algorithm = algorithm or CRYPTO_ALGORITHM
        self._load_module()
    
    def _load_module(self):
        """加载对应的加密模块"""
        if self.algorithm == 'AES-FF1':
            from app01.utils import ipv6_generator as crypto_module
            self._module = crypto_module
            self._encrypt_func = crypto_module.encrypt_mac_address
            self._decrypt_func = crypto_module.decrypt_mac_address
            self._generate_ipv6_func = crypto_module.generate_ipv6
            self._validate_mac_func = crypto_module.validate_mac_address
            
        elif self.algorithm == 'SM4-FPE':
            from app01.utils import ipv6_generator_SM4 as crypto_module
            self._module = crypto_module
            self._encrypt_func = crypto_module.encrypt_mac_address_sm4
            self._decrypt_func = crypto_module.decrypt_mac_address_sm4
            self._generate_ipv6_func = crypto_module.generate_ipv6_sm4
            self._validate_mac_func = crypto_module.validate_mac_address
        
        else:
            raise ValueError(f"不支持的加密算法: {self.algorithm}")
    
    def encrypt_mac_address(self, mac_hex: str) -> str:
        """
        加密MAC地址
        
        Args:
            mac_hex: 12位十六进制MAC地址字符串
            
        Returns:
            str: 加密后的12位十六进制字符串
        """
        return self._encrypt_func(mac_hex)
    
    def decrypt_mac_address(self, encrypted_mac_hex: str) -> str:
        """
        解密MAC地址
        
        Args:
            encrypted_mac_hex: 12位十六进制加密MAC地址
            
        Returns:
            str: 原始12位十六进制MAC地址
        """
        return self._decrypt_func(encrypted_mac_hex)
    
    def generate_ipv6(self, department: int, building: str, service: str, 
                      mac: str, park_name: str = '') -> str:
        """
        生成IPv6地址
        
        Args:
            department: 部门编号 (0-15)
            building: 楼栋名称 (字符串)
            service: 业务类型 (字符串)
            mac: MAC地址 (格式: XX:XX:XX:XX:XX:XX)
            park_name: 园区名称 (可选)
            
        Returns:
            str: 生成的IPv6地址
        """
        return self._generate_ipv6_func(
            department=department,
            building=building,
            service=service,
            mac=mac,
            park_name=park_name
        )
    
    def validate_mac_address(self, mac: str) -> bool:
        """
        验证MAC地址格式
        
        Args:
            mac: MAC地址字符串
            
        Returns:
            bool: True if valid, False otherwise
        """
        return self._validate_mac_func(mac)
    
    def get_algorithm_name(self) -> str:
        """获取当前使用的算法名称"""
        return self.algorithm
    
    def get_algorithm_info(self) -> dict:
        """获取当前算法的详细信息"""
        info = {
            'algorithm': self.algorithm,
            'module': self._module.__name__,
        }
        
        if self.algorithm == 'AES-FF1':
            info.update({
                'standard': 'NIST SP 800-38G',
                'key_length': '128/192/256 bits',
                'description': '国际标准格式保留加密算法',
            })
        elif self.algorithm == 'SM4-FPE':
            info.update({
                'standard': 'GB/T 32907-2016',
                'key_length': '128 bits',
                'description': '中国国密标准格式保留加密算法',
            })
        
        return info


# 创建全局默认加密管理器实例
_default_manager = None

def get_crypto_manager(algorithm: CryptoAlgorithm = None) -> CryptoManager:
    """
    获取加密管理器实例
    
    Args:
        algorithm: 指定算法，如果为None则使用全局默认配置
        
    Returns:
        CryptoManager: 加密管理器实例
    """
    global _default_manager
    
    if algorithm is None:
        # 使用全局默认实例（单例模式）
        if _default_manager is None:
            _default_manager = CryptoManager()
        return _default_manager
    else:
        # 创建指定算法的新实例
        return CryptoManager(algorithm)


# 提供便捷的全局函数（使用默认算法）
def encrypt_mac_address(mac_hex: str) -> str:
    """使用默认算法加密MAC地址"""
    return get_crypto_manager().encrypt_mac_address(mac_hex)


def decrypt_mac_address(encrypted_mac_hex: str) -> str:
    """使用默认算法解密MAC地址"""
    return get_crypto_manager().decrypt_mac_address(encrypted_mac_hex)


def generate_ipv6(department: int, building: str, service: str, 
                  mac: str, park_name: str = '') -> str:
    """使用默认算法生成IPv6地址"""
    return get_crypto_manager().generate_ipv6(
        department=department,
        building=building,
        service=service,
        mac=mac,
        park_name=park_name
    )


def validate_mac_address(mac: str) -> bool:
    """验证MAC地址格式"""
    return get_crypto_manager().validate_mac_address(mac)


def get_current_algorithm() -> str:
    """获取当前使用的加密算法名称"""
    return get_crypto_manager().get_algorithm_name()


def get_algorithm_info() -> dict:
    """获取当前算法的详细信息"""
    return get_crypto_manager().get_algorithm_info()


def set_default_algorithm(algorithm: CryptoAlgorithm):
    """
    设置默认加密算法（运行时修改）
    
    Args:
        algorithm: 'AES-FF1' 或 'SM4-FPE'
    """
    global _default_manager, CRYPTO_ALGORITHM
    CRYPTO_ALGORITHM = algorithm
    _default_manager = None  # 清除缓存，下次调用时重新创建
    print(f"默认加密算法已切换为: {algorithm}")


# 打印当前配置信息
def print_config():
    """打印当前加密配置信息"""
    manager = get_crypto_manager()
    info = manager.get_algorithm_info()
    
    print("=" * 60)
    print("IPv6加密算法配置信息")
    print("=" * 60)
    print(f"当前算法: {info['algorithm']}")
    print(f"标准规范: {info['standard']}")
    print(f"密钥长度: {info['key_length']}")
    print(f"算法描述: {info['description']}")
    print(f"模块路径: {info['module']}")
    print("=" * 60)
    print()
    print("切换算法的方法:")
    print("1. 环境变量: export IPV6_CRYPTO_ALGORITHM=SM4-FPE")
    print("2. Django配置: 在 settings.py 中设置 IPV6_CRYPTO_ALGORITHM")
    print("3. 运行时切换: set_default_algorithm('SM4-FPE')")
    print("=" * 60)


# 测试函数
def test_crypto_manager():
    """测试加密管理器的功能"""
    print("\n" + "=" * 60)
    print("加密管理器测试")
    print("=" * 60)
    
    test_mac = "001122334455"
    
    # 测试两种算法
    for algo in ['AES-FF1', 'SM4-FPE']:
        print(f"\n【测试 {algo} 算法】")
        try:
            manager = get_crypto_manager(algo)
            
            # 加密
            encrypted = manager.encrypt_mac_address(test_mac)
            print(f"  原始MAC: {test_mac}")
            print(f"  加密后:  {encrypted}")
            
            # 解密
            decrypted = manager.decrypt_mac_address(encrypted)
            print(f"  解密后:  {decrypted}")
            
            # 验证
            is_valid = test_mac == decrypted
            print(f"  验证:    {'✓ 通过' if is_valid else '✗ 失败'}")
            
            # IPv6生成
            ipv6 = manager.generate_ipv6(
                department=1,
                building='1号楼',
                service='door_lock',
                mac='00:11:22:33:44:55',
                park_name='北校区'
            )
            print(f"  IPv6:    {ipv6}")
            
        except Exception as e:
            print(f"  错误: {e}")
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == "__main__":
    # 打印配置
    print_config()
    
    # 运行测试
    test_crypto_manager()

