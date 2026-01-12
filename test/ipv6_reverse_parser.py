#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
IPv6地址逆向解析脚本
功能：将生成的IPv6地址解析回原始字段（前缀、园区、楼栋、业务类型、MAC地址）
作者：南昌大学物联网IPv6地址管理系统
日期：2025-11-24

使用方法：
    python ipv6_reverse_parser.py
    或
    python ipv6_reverse_parser.py 240c:c901:a:a:1234:5678:90ab:cdef
"""

import ipaddress
import sys
import hashlib

# ==================== 配置信息 ====================

# AES-FF1 加密配置（必须与生成时使用的配置一致）
AES_FF1_KEY = "IPv6AddressSecretKeyForMACEncryption123"  # 32字节密钥
AES_FF1_TWEAK = "MAC_ENC"  # 调整参数

# 前缀配置
IPV6_PREFIX = "240c:c901:a:a"  # 固定前缀（64位）

# 园区楼栋映射（与系统中的PARK_BUILDING_MAPPING保持一致）
PARK_BUILDING_MAPPING = {
    '前湖北区': [
        '办公楼', '学工楼', '慧源楼', '图书馆', '安保楼', '研究生院', '室内体育馆', 
        '白帆运动场', '游泳馆', '校医院', '音乐厅', '建工楼', '汽车电子城',
        '1栋学生公寓', '2栋学生公寓', '3栋学生公寓', '4栋学生公寓', '5栋学生公寓',
        '7栋学生公寓', '8栋学生公寓', '9栋学生公寓', '10栋学生公寓'
    ],
    '前湖南区': [
        '第一实验大楼', '第二实验大楼', '第三实验大楼', '第四实验大楼', '第五实验大楼', 
        '第六实验大楼', '第一教学楼', '第二教学楼', '南院食堂',
        '1栋学生公寓', '2栋学生公寓', '3栋学生公寓', '4栋学生公寓', '5栋学生公寓',
        '7栋学生公寓', '8栋学生公寓', '9栋学生公寓', '10栋学生公寓'
    ],
    '青山湖区': [
        '行政楼', '物理楼', '软件楼', '生物楼', '雅思楼', '图书馆', '逸夫馆',
        '分析测试中心', '食品中心', '转换大楼', '成教学院', '中加实验室',
        '1栋学生公寓', '2栋学生公寓', '3栋学生公寓', '4栋学生公寓', '5栋学生公寓',
        '7栋学生公寓', '8栋学生公寓', '9栋学生公寓', '10栋学生公寓'
    ],
    '东湖区': [
        '行政楼', '研究生楼', '图书馆', '基础大楼', '继教楼', '学生活动中心',
        '后勤办公楼', '保卫处楼',
        '1栋学生公寓', '2栋学生公寓', '3栋学生公寓', '4栋学生公寓', '5栋学生公寓',
        '7栋学生公寓', '8栋学生公寓', '9栋学生公寓', '10栋学生公寓'
    ]
}

# 业务类型映射
BUSINESS_TYPE_MAPPING = {
    1: ('door_lock', '门锁'),
    2: ('monitor', '监控'),
    3: ('fingerprint', '指纹机'),
    4: ('gate', '闸机'),
}

# ==================== pyffx库支持检查 ====================

try:
    from pyffx import String
    HAS_PYFFX = True
    print("✅ 检测到pyffx库，支持MAC地址解密")
except ImportError:
    HAS_PYFFX = False
    print("⚠️  警告: 未安装pyffx库，无法解密MAC地址")
    print("   安装方法: pip install pyffx")

# ==================== 解密函数 ====================

def decrypt_mac_address(encrypted_mac_hex: str) -> str:
    """
    解密MAC地址（需要pyffx库支持）
    
    Args:
        encrypted_mac_hex: 12位十六进制加密MAC地址
        
    Returns:
        str: 原始12位十六进制MAC地址
    """
    if HAS_PYFFX:
        try:
            hex_alphabet = "0123456789abcdef"
            ff1 = String(AES_FF1_KEY.encode(), hex_alphabet, 12)
            decrypted = ff1.decrypt(encrypted_mac_hex)
            return decrypted
        except Exception as e:
            print(f"❌ AES-FF1解密失败: {e}")
            return encrypted_mac_hex  # 返回加密值
    else:
        print("⚠️  无法解密MAC地址（需要安装pyffx库）")
        return encrypted_mac_hex

# ==================== 逆向查找函数 ====================

def get_park_and_building_by_id(building_id: int) -> tuple:
    """
    根据楼栋ID反查园区和楼栋名称
    
    Args:
        building_id: 楼栋ID (1-256)
        
    Returns:
        tuple: (园区名称, 楼栋名称) 或 (None, None)
    """
    for park_name, buildings in PARK_BUILDING_MAPPING.items():
        if 1 <= building_id <= len(buildings):
            building_name = buildings[building_id - 1]
            return park_name, building_name
    return None, None

def get_business_type_by_id(business_id: int) -> tuple:
    """
    根据业务类型ID获取业务类型信息
    
    Args:
        business_id: 业务类型ID (1-4)
        
    Returns:
        tuple: (英文名, 中文名) 或 (None, None)
    """
    return BUSINESS_TYPE_MAPPING.get(business_id, (None, None))

# ==================== IPv6逆向解析核心函数 ====================

def parse_ipv6_address(ipv6_str: str) -> dict:
    """
    解析IPv6地址，提取各个字段
    
    Args:
        ipv6_str: IPv6地址字符串
        
    Returns:
        dict: 包含解析结果的字典
        {
            'success': bool,
            'ipv6_address': str,
            'prefix': str,
            'department_id': int,
            'building_id': int,
            'park_name': str,
            'building_name': str,
            'business_type_id': int,
            'business_type': str,
            'business_type_cn': str,
            'encrypted_mac': str,
            'decrypted_mac': str,
            'mac_address': str,  # 格式化的MAC地址 (XX:XX:XX:XX:XX:XX)
            'error': str
        }
    """
    result = {
        'success': False,
        'ipv6_address': ipv6_str,
        'error': None
    }
    
    try:
        # 1. 验证IPv6地址格式
        ipv6_obj = ipaddress.IPv6Address(ipv6_str)
        ipv6_exploded = ipv6_obj.exploded  # 完整格式
        
        # 2. 分割为8段
        parts = ipv6_exploded.split(':')
        
        if len(parts) != 8:
            result['error'] = f"IPv6地址段数不正确，应为8段，实际{len(parts)}段"
            return result
        
        # 3. 验证前缀
        prefix_parts = ':'.join(parts[:4])
        expected_prefix = IPV6_PREFIX.lower()
        
        # 将前缀标准化为完整格式进行比较
        prefix_obj = ipaddress.IPv6Address(prefix_parts + "::")
        expected_obj = ipaddress.IPv6Address(expected_prefix + "::")
        
        if prefix_obj.exploded[:19] != expected_obj.exploded[:19]:
            result['error'] = f"IPv6前缀不匹配，期望: {expected_prefix}, 实际: {prefix_parts}"
            return result
        
        result['prefix'] = IPV6_PREFIX
        
        # 4. 解析第5段（部门4位 + 楼栋8位 + 业务类型4位 = 16位）
        segment5 = parts[4]
        segment5_int = int(segment5, 16)  # 转为整数
        segment5_bin = f"{segment5_int:016b}"  # 转为16位二进制
        
        # 提取各个字段
        dept_bin = segment5_bin[0:4]    # 前4位
        build_bin = segment5_bin[4:12]  # 中间8位
        service_bin = segment5_bin[12:16]  # 后4位
        
        department_id = int(dept_bin, 2)
        building_id = int(build_bin, 2)
        business_type_id = int(service_bin, 2)
        
        result['department_id'] = department_id
        result['building_id'] = building_id
        result['business_type_id'] = business_type_id
        
        # 5. 反查园区和楼栋
        park_name, building_name = get_park_and_building_by_id(building_id)
        result['park_name'] = park_name if park_name else "未知园区"
        result['building_name'] = building_name if building_name else "未知楼栋"
        
        # 6. 反查业务类型
        business_type, business_type_cn = get_business_type_by_id(business_type_id)
        result['business_type'] = business_type if business_type else "unknown"
        result['business_type_cn'] = business_type_cn if business_type_cn else "未知业务"
        
        # 7. 提取加密的MAC地址（第6-8段，共12位十六进制）
        encrypted_mac_hex = parts[5] + parts[6] + parts[7]
        result['encrypted_mac'] = encrypted_mac_hex
        
        # 8. 解密MAC地址
        decrypted_mac_hex = decrypt_mac_address(encrypted_mac_hex)
        result['decrypted_mac'] = decrypted_mac_hex
        
        # 9. 格式化MAC地址为标准格式 (XX:XX:XX:XX:XX:XX)
        if len(decrypted_mac_hex) == 12:
            mac_formatted = ':'.join([
                decrypted_mac_hex[i:i+2].upper() 
                for i in range(0, 12, 2)
            ])
            result['mac_address'] = mac_formatted
        else:
            result['mac_address'] = decrypted_mac_hex
        
        result['success'] = True
        
    except ValueError as e:
        result['error'] = f"IPv6地址格式错误: {e}"
    except Exception as e:
        result['error'] = f"解析失败: {e}"
    
    return result

# ==================== 结果展示函数 ====================

def print_parse_result(result: dict):
    """
    美化打印解析结果
    
    Args:
        result: parse_ipv6_address返回的结果字典
    """
    print("\n" + "="*70)
    print("IPv6地址逆向解析结果")
    print("="*70)
    
    if not result['success']:
        print(f"❌ 解析失败: {result['error']}")
        return
    
    print(f"\n📍 原始IPv6地址: {result['ipv6_address']}")
    print(f"\n{'='*70}")
    print("解析字段详情:")
    print(f"{'='*70}")
    
    print(f"\n1️⃣  前缀 (Prefix)")
    print(f"   └─ {result['prefix']}")
    
    print(f"\n2️⃣  园区 (Park/Department)")
    print(f"   ├─ 园区ID: {result['department_id']}")
    print(f"   └─ 园区名称: {result['park_name']}")
    
    print(f"\n3️⃣  楼栋 (Building)")
    print(f"   ├─ 楼栋ID: {result['building_id']}")
    print(f"   └─ 楼栋名称: {result['building_name']}")
    
    print(f"\n4️⃣  业务类型 (Business Type)")
    print(f"   ├─ 业务类型ID: {result['business_type_id']}")
    print(f"   ├─ 英文名称: {result['business_type']}")
    print(f"   └─ 中文名称: {result['business_type_cn']}")
    
    print(f"\n5️⃣  MAC地址 (MAC Address)")
    print(f"   ├─ 加密MAC: {result['encrypted_mac']}")
    print(f"   ├─ 解密MAC: {result['decrypted_mac']}")
    print(f"   └─ 标准格式: {result['mac_address']}")
    
    if not HAS_PYFFX:
        print(f"\n   ⚠️  注意: 未安装pyffx库，MAC地址未解密")
        print(f"   ⚠️  安装方法: pip install pyffx")
    
    print(f"\n{'='*70}")
    print("✅ 解析完成")
    print(f"{'='*70}\n")

# ==================== 批量解析函数 ====================

def batch_parse_ipv6_addresses(ipv6_list: list) -> list:
    """
    批量解析多个IPv6地址
    
    Args:
        ipv6_list: IPv6地址列表
        
    Returns:
        list: 解析结果列表
    """
    results = []
    for ipv6_addr in ipv6_list:
        result = parse_ipv6_address(ipv6_addr)
        results.append(result)
    return results

# ==================== 交互式输入函数 ====================

def interactive_parse():
    """
    交互式解析模式
    """
    print("\n" + "="*70)
    print("IPv6地址逆向解析工具")
    print("="*70)
    print("\n请输入IPv6地址（输入 'quit' 或 'exit' 退出）:")
    
    while True:
        try:
            ipv6_input = input("\nIPv6地址 > ").strip()
            
            if ipv6_input.lower() in ['quit', 'exit', 'q']:
                print("\n👋 再见！")
                break
            
            if not ipv6_input:
                continue
            
            result = parse_ipv6_address(ipv6_input)
            print_parse_result(result)
            
        except KeyboardInterrupt:
            print("\n\n👋 再见！")
            break
        except EOFError:
            print("\n\n👋 再见！")
            break

# ==================== 主函数 ====================

def main():
    """
    主函数
    """
    # 检查命令行参数
    if len(sys.argv) > 1:
        # 如果提供了IPv6地址作为参数
        ipv6_address = sys.argv[1]
        result = parse_ipv6_address(ipv6_address)
        print_parse_result(result)
    else:
        # 交互式模式
        interactive_parse()

# ==================== 测试示例 ====================

def test_examples():
    """
    测试示例
    """
    print("\n" + "="*70)
    print("测试示例")
    print("="*70)
    
    # 示例IPv6地址（需要根据实际生成的地址进行测试）
    test_addresses = [
        "240c:c901:a:a:1011:1234:5678:90ab",  # 示例1
        "240c:c901:a:a:2022:abcd:ef12:3456",  # 示例2
    ]
    
    print("\n⚠️  注意: 以下为示例地址，请替换为实际生成的IPv6地址进行测试\n")
    
    for ipv6_addr in test_addresses:
        result = parse_ipv6_address(ipv6_addr)
        print_parse_result(result)

# ==================== 程序入口 ====================

if __name__ == "__main__":
    main()
    
    # 如果想运行测试示例，取消下面的注释
    # test_examples()

