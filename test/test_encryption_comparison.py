#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
加密算法对比测试脚本
对比 AES-FF1 和 SM4-FPE 两种加密算法在MAC地址加密中的表现
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 设置Django环境（如果需要使用models）
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'day16.settings')

try:
    import django
    django.setup()
except:
    pass

# 导入两种加密模块
try:
    from app01.utils import ipv6_generator as aes_module
    has_aes = True
except ImportError as e:
    print(f"警告: 无法导入AES-FF1模块: {e}")
    has_aes = False

try:
    from app01.utils import ipv6_generator_SM4 as sm4_module
    has_sm4 = True
except ImportError as e:
    print(f"警告: 无法导入SM4-FPE模块: {e}")
    has_sm4 = False


def print_separator(char='=', length=70):
    """打印分隔线"""
    print(char * length)


def print_title(title):
    """打印标题"""
    print_separator()
    print(f"  {title}")
    print_separator()


def test_mac_encryption_comparison():
    """
    对比测试两种加密算法的MAC地址加密功能
    """
    print_title("MAC地址加密算法对比测试")
    
    test_macs = [
        "00:11:22:33:44:55",
        "aa:bb:cc:dd:ee:ff",
        "12:34:56:78:9a:bc",
        "ff:ff:ff:ff:ff:ff",
        "00:00:00:00:00:00"
    ]
    
    print(f"\n{'原始MAC地址':<20} {'AES-FF1加密':<20} {'SM4-FPE加密':<20}")
    print("-" * 70)
    
    for mac in test_macs:
        mac_hex = mac.replace(":", "").lower()
        
        # AES-FF1 加密
        if has_aes:
            try:
                aes_encrypted = aes_module.encrypt_mac_address(mac_hex)
            except Exception as e:
                aes_encrypted = f"Error: {str(e)[:10]}"
        else:
            aes_encrypted = "N/A"
        
        # SM4-FPE 加密
        if has_sm4:
            try:
                sm4_encrypted = sm4_module.encrypt_mac_address_sm4(mac_hex)
            except Exception as e:
                sm4_encrypted = f"Error: {str(e)[:10]}"
        else:
            sm4_encrypted = "N/A"
        
        print(f"{mac_hex:<20} {aes_encrypted:<20} {sm4_encrypted:<20}")


def test_encryption_decryption():
    """
    测试加密解密的可逆性
    """
    print("\n")
    print_title("加密解密可逆性测试")
    
    test_mac = "D83ADD5BA802"  # 001122334455、D83ADD5BA802 d83add5ba802
    
    print(f"\n测试MAC地址: {test_mac}\n")
    
    # 测试 AES-FF1
    if has_aes:
        print("【AES-FF1算法】")
        try:
            encrypted = aes_module.encrypt_mac_address(test_mac)
            decrypted = aes_module.decrypt_mac_address(encrypted)
            
            print(f"  原始MAC:   {test_mac}")
            print(f"  加密后:    {encrypted}")
            print(f"  解密后:    {decrypted}")
        except Exception as e:
            print(f"  测试失败: {e}")
    else:
        print("【AES-FF1算法】: 模块未加载")
    
    print()
    
    # 测试 SM4-FPE
    if has_sm4:
        print("【SM4-FPE算法】")
        try:
            encrypted = sm4_module.encrypt_mac_address_sm4(test_mac)
            decrypted = sm4_module.decrypt_mac_address_sm4(encrypted)
            
            print(f"  原始MAC:   {test_mac}")
            print(f"  加密后:    {encrypted}")
            print(f"  解密后:    {decrypted}")
        except Exception as e:
            print(f"  测试失败: {e}")
    else:
        print("【SM4-FPE算法】: 模块未加载")


def test_ipv6_generation():
    """
    测试IPv6地址生成
    """
    print("\n")
    print_title("IPv6地址生成对比测试")
    
    test_params = {
        'department': 1,
        'building': '实验楼A',
        'service': 'door_lock',
        'mac': '00:11:22:33:44:55',
        'park_name': '北校区'
    }
    
    print("\n测试参数:")
    print(f"  园区: {test_params.get('park_name', '未指定')}")
    print(f"  部门: {test_params['department']}")
    print(f"  楼栋: {test_params['building']}")
    print(f"  业务类型: {test_params['service']}")
    print(f"  MAC地址: {test_params['mac']}")
    print()
    
    # 使用 AES-FF1 生成
    if has_aes:
        print("【使用AES-FF1生成的IPv6地址】")
        try:
            ipv6_aes = aes_module.generate_ipv6(**test_params)
            print(f"  {ipv6_aes}")
        except Exception as e:
            print(f"  生成失败: {e}")
    else:
        print("【AES-FF1】: 模块未加载")
    
    print()
    
    # 使用 SM4-FPE 生成
    if has_sm4:
        print("【使用SM4-FPE生成的IPv6地址】")
        try:
            ipv6_sm4 = sm4_module.generate_ipv6_sm4(**test_params)
            print(f"  {ipv6_sm4}")
        except Exception as e:
            print(f"  生成失败: {e}")
    else:
        print("【SM4-FPE】: 模块未加载")


def test_performance():
    """
    性能测试（简单对比）
    """
    print("\n")
    print_title("性能对比测试")
    
    import time
    
    test_mac = "001122334455"
    iterations = 1000
    
    print(f"\n测试迭代次数: {iterations}\n")
    
    # AES-FF1 性能测试
    if has_aes:
        print("【AES-FF1算法】")
        try:
            start_time = time.time()
            for _ in range(iterations):
                aes_module.encrypt_mac_address(test_mac)
            aes_time = time.time() - start_time
            print(f"  加密 {iterations} 次耗时: {aes_time:.4f} 秒")
            print(f"  平均每次加密: {aes_time/iterations*1000:.4f} 毫秒")
        except Exception as e:
            print(f"  测试失败: {e}")
    else:
        print("【AES-FF1算法】: 模块未加载")
    
    print()
    
    # SM4-FPE 性能测试
    if has_sm4:
        print("【SM4-FPE算法】")
        try:
            start_time = time.time()
            for _ in range(iterations):
                sm4_module.encrypt_mac_address_sm4(test_mac)
            sm4_time = time.time() - start_time
            print(f"  加密 {iterations} 次耗时: {sm4_time:.4f} 秒")
            print(f"  平均每次加密: {sm4_time/iterations*1000:.4f} 毫秒")
        except Exception as e:
            print(f"  测试失败: {e}")
    else:
        print("【SM4-FPE算法】: 模块未加载")


def print_algorithm_info():
    """
    打印算法信息
    """
    print("\n")
    print_title("算法特性对比")
    
    print("""
┌─────────────────┬──────────────────────┬──────────────────────┐
│     特性        │      AES-FF1         │      SM4-FPE         │
├─────────────────┼──────────────────────┼──────────────────────┤
│ 标准            │ NIST SP 800-38G      │ 国密GB/T 32907-2016  │
│ 密钥长度        │ 128/192/256位        │ 128位                │
│ 算法来源        │ 美国国家标准         │ 中国国家标准         │
│ 格式保留        │ ✓ 是                 │ ✓ 是                 │
│ 可逆性          │ ✓ 支持加密解密       │ ✓ 支持加密解密       │
│ 实现方式        │ pyffx库 (FF1标准)    │ Feistel网络 + SM4    │
│ 应用场景        │ 国际标准、通用场景   │ 国密要求、政府金融   │
│ 安全性          │ 高（AES成熟算法）    │ 高（国密认证算法）   │
└─────────────────┴──────────────────────┴──────────────────────┘

说明:
  • 两种算法都是格式保留加密，加密后的MAC地址仍保持12位十六进制格式
  • AES-FF1适用于国际化项目和通用场景
  • SM4-FPE适用于需要符合中国国密标准的项目
  • 可以根据项目需求选择合适的加密算法
    """)


def main():
    """
    主函数
    """
    print("\n")
    print("=" * 70)
    print("  IPv6地址生成系统 - 加密算法对比测试工具")
    print("=" * 70)
    
    if not has_aes and not has_sm4:
        print("\n错误: 无法加载任何加密模块，请检查安装")
        return
    
    # 运行所有测试
    test_mac_encryption_comparison()
    test_encryption_decryption()
    test_ipv6_generation()
    test_performance()
    print_algorithm_info()
    
    print("\n")
    print_separator()
    print("  测试完成！")
    print_separator()
    print()


if __name__ == "__main__":
    main()

