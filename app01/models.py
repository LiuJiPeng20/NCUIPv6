from django.db import models


# Campus building mapping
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

# Generate building choices list
BUILDING_CHOICES = []
for park, buildings in PARK_BUILDING_MAPPING.items():
    for building in buildings:
        BUILDING_CHOICES.append((building, building))

# Business type choices
BUSINESS_TYPE_CHOICES = [
    ('door_lock', '门锁'),
    ('monitor', '监控'),
    ('fingerprint', '指纹机'),
    ('gate', '闸机'),
]

class Admin(models.Model):
    """Admin model"""
    username = models.CharField(verbose_name="用户名", max_length=32)
    password = models.CharField(verbose_name="密码", max_length=64)

    def __str__(self):
        return self.username

class Department(models.Model):
    """Department/Campus model"""
    title = models.CharField(verbose_name='标题', max_length=32)

    def __str__(self):
        return self.title


class UserInfo(models.Model):
    """User model"""
    name = models.CharField(verbose_name="姓名", max_length=16)
    password = models.CharField(verbose_name="密码", max_length=64)
    create_time = models.DateTimeField(verbose_name="注册时间")
    depart = models.ForeignKey(verbose_name="园区", to="Department", to_field="id", on_delete=models.CASCADE)

    def __str__(self):
        return self.name


class PrettyNum(models.Model):
    """IPv6 address binding model"""
    user = models.CharField(verbose_name="用户", max_length=32)
    ipv6_address = models.CharField(verbose_name="IPv6地址", max_length=45, unique=True)
    mac_address = models.CharField(verbose_name="MAC地址", max_length=17, null=True, blank=True)
    department = models.ForeignKey(verbose_name="园区", to="Department", on_delete=models.CASCADE, null=True, blank=True)
    building = models.CharField(verbose_name="楼栋", max_length=50, choices=BUILDING_CHOICES, default='办公楼', null=True, blank=True)

    # API status fields
    SEND_STATUS_CHOICES = [
        ('pending', '待发送'),
        ('bound', '绑定成功'),
        ('failed', '发送失败'),
        ('bind_failed', '绑定失败'),
        ('retrying', '重试中'),
    ]
    send_status = models.CharField(verbose_name="绑定状态", max_length=15, choices=SEND_STATUS_CHOICES, default='pending')
    last_send_time = models.DateTimeField(verbose_name="最后发送时间", null=True, blank=True)
    retry_count = models.IntegerField(verbose_name="重试次数", default=0)
    next_retry_time = models.DateTimeField(verbose_name="下次重试时间", null=True, blank=True)
    api_response = models.TextField(verbose_name="API响应", null=True, blank=True)

    def __str__(self):
        return self.ipv6_address
    
    def get_error_message(self):
        """Get error message when binding fails"""
        if self.send_status == 'bind_failed' and self.api_response:
            try:
                import json
                data = json.loads(self.api_response)
                return data.get('error_message', 'Unknown error')
            except:
                return 'Failed to parse error message'
        return None


class Device(models.Model):
    """Device model"""
    user = models.CharField(verbose_name="用户", max_length=32)
    create_time = models.DateTimeField(verbose_name="审批时间")
    department = models.ForeignKey(verbose_name="园区", to="Department", on_delete=models.CASCADE)
    building = models.CharField(verbose_name="楼栋", max_length=50, choices=BUILDING_CHOICES, default='办公楼')
    business_type = models.CharField(verbose_name="业务类型", max_length=20, choices=BUSINESS_TYPE_CHOICES, default='door_lock')
    duid = models.CharField(verbose_name="DUID", max_length=64, unique=True, null=True, blank=True)
    mac_address = models.CharField(verbose_name="设备MAC", max_length=17, unique=True, null=True, blank=True)
    
    STATUS_CHOICES = [
        ('online', '在线'),
        ('offline', '已下线'),
    ]
    status = models.CharField(verbose_name="设备状态", max_length=10, choices=STATUS_CHOICES, default='online')
    
    def __str__(self):
        return f"{self.building} - {self.mac_address}"


class DeviceApproval(models.Model):
    """Device approval model"""
    user = models.CharField(verbose_name="用户", max_length=32)
    department = models.ForeignKey(verbose_name="园区", to="Department", on_delete=models.CASCADE)
    building = models.CharField(verbose_name="楼栋", max_length=50, choices=BUILDING_CHOICES, default='办公楼')
    business_type = models.CharField(verbose_name="业务类型", max_length=20, choices=BUSINESS_TYPE_CHOICES, default='door_lock')
    duid = models.CharField(verbose_name="DUID", max_length=64, null=True, blank=True)
    mac_address = models.CharField(verbose_name="设备MAC", max_length=17, null=True, blank=True)

    status_choices = (
        (0, "不同意"),
        (1, "同意"),
        (2, "审批中"),
    )
    status = models.SmallIntegerField(verbose_name="状态", choices=status_choices, default=2)

    def __str__(self):
        return f"{self.user} - {self.department.title} - {self.building}"


class IPv6Config(models.Model):
    """IPv6 configuration model"""
    admin_name = models.CharField(verbose_name="管理员名", max_length=32)
    vlan_id = models.IntegerField(verbose_name="业务VLAN", help_text="VLAN范围在2-4094")
    gateway = models.CharField(verbose_name="业务网关", max_length=64, help_text="例如：240C:C901:A:A::1/64")
    business_type = models.CharField(verbose_name="业务类型", max_length=20, choices=BUSINESS_TYPE_CHOICES, default='door_lock')
    dhcp_relay = models.CharField(verbose_name="DHCP服务器中继地址", max_length=64, help_text="例如：2001:250:6c00:3:8241:26ff:fe5f:ee2e")
    
    SEND_STATUS_CHOICES = [
        ('pending', '待发送'),
        ('sent', '已发送'),
        ('success', '发送成功'),
        ('failed', '发送失败'),
    ]
    send_status = models.CharField(verbose_name="发送状态", max_length=10, choices=SEND_STATUS_CHOICES, default='pending')
    create_time = models.DateTimeField(verbose_name="创建时间", auto_now_add=True)
    update_time = models.DateTimeField(verbose_name="更新时间", auto_now=True)
    api_response = models.TextField(verbose_name="API响应", null=True, blank=True)
    
    def __str__(self):
        return f"VLAN{self.vlan_id} - {self.admin_name} - {self.get_business_type_display()}"


class ACLAccessRule(models.Model):
    """ACL access rule model"""
    source_business_type = models.CharField(verbose_name="业务类型", max_length=20, choices=BUSINESS_TYPE_CHOICES)
    target_business_type = models.CharField(verbose_name="被访问业务类型", max_length=20, choices=BUSINESS_TYPE_CHOICES)
    create_time = models.DateTimeField(verbose_name="创建时间", auto_now_add=True)
    update_time = models.DateTimeField(verbose_name="更新时间", auto_now=True)
    
    class Meta:
        unique_together = ('source_business_type', 'target_business_type')
        verbose_name = "ACL访问规则"
        verbose_name_plural = "ACL访问规则"
    
    def __str__(self):
        return f"{self.get_source_business_type_display()} -> {self.get_target_business_type_display()}"


class Lease6(models.Model):
    """Lease6 model - reads from keadhcp database lease6 table"""
    address = models.BinaryField(verbose_name="IPv6地址", primary_key=True)
    duid = models.BinaryField(verbose_name="DUID", null=True, blank=True)
    hostname = models.CharField(verbose_name="主机名", max_length=255, null=True, blank=True)
    hwaddr = models.BinaryField(verbose_name="MAC地址", null=True, blank=True)
    expire = models.DateTimeField(verbose_name="到期时间", null=True, blank=True)
    
    class Meta:
        managed = False
        db_table = 'lease6'
        verbose_name = "IPv6租约"
        verbose_name_plural = "IPv6租约"
    
    def __str__(self):
        return self.get_address_formatted()
    
    def get_address_formatted(self):
        """Convert binary IPv6 address to standard format"""
        if self.address:
            addr_bytes = bytes(self.address)
            if len(addr_bytes) == 16:
                parts = []
                for i in range(0, 16, 2):
                    part = f'{addr_bytes[i]:02X}{addr_bytes[i+1]:02X}'
                    parts.append(part)
                return ':'.join(parts)
        return ''
    
    def get_duid_hex(self):
        """Convert binary DUID to hex string"""
        if self.duid:
            return ':'.join([f'{b:02X}' for b in self.duid])
        return ''
    
    def get_hwaddr_hex(self):
        """Convert binary MAC address to MAC format"""
        if self.hwaddr:
            return ':'.join([f'{b:02X}' for b in self.hwaddr])
        return ''

