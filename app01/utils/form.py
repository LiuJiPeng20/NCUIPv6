from app01 import models
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError
from django import forms
from app01.utils.bootstrap import BootStrapModelForm
from app01.utils.encrypt import md5 # 导入 md5 函数


class UserModelForm(BootStrapModelForm):
    name = forms.CharField(
        min_length=3,
        label="用户名",
        widget=forms.TextInput(attrs={"class": "form-control"})
    )

    class Meta:
        model = models.UserInfo
        fields = ["name", "password", "create_time","depart"]

# 验证方式 (统一登录表单)
class CombinedLoginForm(forms.Form):
    username = forms.CharField(
        label="用户名",
        widget=forms.TextInput(attrs={"class": "form-control"}),
        required=True
    )
    password = forms.CharField(
        label="密码",
        widget=forms.PasswordInput(attrs={"class": "form-control", "render_value": True}),
        required=True
    )
    code = forms.CharField(
        label="验证码",
        widget=forms.TextInput(attrs={"class": "form-control"}),
        required=True
    )
    # 身份选择字段
    identity_choices = (
        ('admin', '管理员'),
        ('user', '用户'),
    )
    identity = forms.ChoiceField(
        label="登录身份",
        choices=identity_choices,
        widget=forms.RadioSelect(attrs={"class": "form-check-input"}),
        initial='admin',
        required=True
    )

    # 移除 __init__ 方法和 _password_from_clean_password 属性

    def clean_password(self):
        pwd = self.cleaned_data.get("password")
        return pwd # clean_password 不再进行加密，直接返回原始密码

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get('username')
        password = cleaned_data.get('password') # 此时获取的是原始密码
        identity = cleaned_data.get('identity')

        if not username or not password or not identity:
            return cleaned_data # 让各自字段的错误显示

        password_to_check = password
        if identity == 'admin':
            password_to_check = md5(password) # 对管理员密码进行MD5加密
            admin_object = models.Admin.objects.filter(username=username, password=password_to_check).first()
            if not admin_object:
                raise ValidationError("管理员用户名或密码错误")
            self.user_object = admin_object
        elif identity == 'user':
            user_object = models.UserInfo.objects.filter(name=username, password=password_to_check).first()
            if not user_object:
                raise ValidationError("用户用户名或密码错误")
            self.user_object = user_object

        # 关键：将加密后的密码更新到 cleaned_data 中，以便后续视图函数使用
        if identity == 'admin':
            cleaned_data['password'] = password_to_check

        return cleaned_data


class PrettyModelForm(BootStrapModelForm):
    class Meta:
        model = models.PrettyNum
        fields = ["ipv6_address", "user", "mac_address"]

    def clean_ipv6_address(self):
        txt_ipv6_address = self.cleaned_data["ipv6_address"]
        exists = models.PrettyNum.objects.filter(ipv6_address=txt_ipv6_address).exists()
        if exists:
            raise ValidationError("IPv6地址已存在")
        return txt_ipv6_address


class PrettyEditModelForm(BootStrapModelForm):
    class Meta:
        model = models.PrettyNum
        fields = ['ipv6_address', "user", "mac_address"]

    def clean_ipv6_address(self):
        txt_ipv6_address = self.cleaned_data["ipv6_address"]
        exists = models.PrettyNum.objects.exclude(id=self.instance.pk).filter(ipv6_address=txt_ipv6_address).exists()
        if exists:
            raise ValidationError("IPv6地址已存在")
        return txt_ipv6_address


class DeviceModelForm(BootStrapModelForm):
    class Meta:
        model = models.Device
        # 管理员只读，不能编辑
        fields = "__all__"
        widgets = {
            'user': forms.TextInput(attrs={'disabled': True}),
            'create_time': forms.DateTimeInput(attrs={'disabled': True}),
            'department': forms.Select(attrs={'disabled': True}),
            'building': forms.Select(attrs={'disabled': True}),
            'business_type': forms.Select(attrs={'disabled': True}),
            'duid': forms.TextInput(attrs={'disabled': True}),
            'mac_address': forms.TextInput(attrs={'disabled': True}),
        }


class DeviceApprovalModelForm(BootStrapModelForm):
    # 重新定义用户字段，设置为disabled
    user = forms.CharField(label="用户", disabled=True, required=False)
    
    # 自定义业务类型字段
    business_type = forms.ChoiceField(
        label="业务类型",
        choices=models.BUSINESS_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    # 自定义园区字段
    department = forms.ModelChoiceField(
        label="园区",
        queryset=models.Department.objects.all(),
        widget=forms.Select(attrs={
            'class': 'form-control',
            'id': 'id_department'
        })
    )
    
    # 自定义楼栋字段
    building = forms.ChoiceField(
        label="楼栋",
        choices=[('', '请选择楼栋')],
        widget=forms.Select(attrs={
            'class': 'form-control',
            'id': 'id_building'
        })
    )
    
    # 自定义DUID和MAC地址字段，添加placeholder提示
    duid = forms.CharField(
        label="DUID", 
        max_length=64, 
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': '00:01:00:01:2B:6F:B5:91:00:00:00:00:00:00',
            'class': 'form-control'
        })
    )
    
    mac_address = forms.CharField(
        label="设备MAC", 
        max_length=17, 
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': '00:00:00:00:00:00',
            'class': 'form-control'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 在BootStrap处理完成后，重新设置我们想要的placeholder
        self.fields['duid'].widget.attrs['placeholder'] = '格式：00:01:00:01:2B:6F:B5:91:00:00:00:00:00:00'
        self.fields['mac_address'].widget.attrs['placeholder'] = '格式：00:00:00:00:00:00'
        
        # 初始化楼栋选择列表
        building_choices = [('', '请选择楼栋')]
        
        # 如果是编辑模式，且实例有部门和楼栋值，则添加当前部门的所有楼栋
        if self.instance and self.instance.pk and self.instance.department:
            department_name = self.instance.department.title
            if department_name in models.PARK_BUILDING_MAPPING:
                for building in models.PARK_BUILDING_MAPPING[department_name]:
                    building_choices.append((building, building))
        
        # 更新楼栋字段的choices和widget属性
        # 为了避免验证错误，添加所有可能的楼栋选项
        all_buildings = [('', '请选择楼栋')]
        for park_name, buildings in models.PARK_BUILDING_MAPPING.items():
            for building in buildings:
                all_buildings.append((building, building))
        
        self.fields['building'].choices = all_buildings
        self.fields['building'].widget.attrs.update({
            'class': 'form-control',
            'id': 'id_building',
            'data-current-value': self.instance.building if self.instance and self.instance.pk else ''
        })

    def clean_building(self):
        """自定义楼栋字段验证"""
        building = self.cleaned_data.get('building')
        department = self.cleaned_data.get('department')
        
        if not building:
            raise ValidationError("请选择楼栋")
        
        # 如果有选择园区，验证楼栋是否属于该园区
        if department:
            department_name = department.title
            valid_buildings = models.PARK_BUILDING_MAPPING.get(department_name, [])
            if building not in valid_buildings:
                raise ValidationError(f"楼栋 '{building}' 不属于园区 '{department_name}'")
        else:
            # 如果没有选择园区，验证楼栋是否在所有可用楼栋中
            all_buildings = []
            for buildings in models.PARK_BUILDING_MAPPING.values():
                all_buildings.extend(buildings)
            if building not in all_buildings:
                raise ValidationError(f"楼栋 '{building}' 不是有效的楼栋选项")
        
        return building
    
    def clean(self):
        """整体表单验证"""
        cleaned_data = super().clean()
        department = cleaned_data.get('department')
        building = cleaned_data.get('building')
        
        # 确保园区和楼栋的组合是有效的
        if department and building:
            department_name = department.title
            valid_buildings = models.PARK_BUILDING_MAPPING.get(department_name, [])
            if building not in valid_buildings:
                self.add_error('building', f"楼栋 '{building}' 不属于所选园区 '{department_name}'")
        
        return cleaned_data

    class Meta:
        model = models.DeviceApproval
        # 指定字段顺序：用户、业务类型、园区、楼栋、DUID、MAC地址
        # 删除status字段，用户填写时不需要看到
        fields = ["user", "business_type", "department", "building", "duid", "mac_address"]


class IPv6ConfigModelForm(BootStrapModelForm):
    """ IPv6地址配置表单 """
    
    admin_name = forms.CharField(
        label="管理员名",
        max_length=32,
        widget=forms.HiddenInput()  # 隐藏字段，不在界面显示
    )
    
    vlan_id = forms.IntegerField(
        label="业务VLAN",
        widget=forms.NumberInput(attrs={
            'placeholder': 'VLAN范围在2-4094',
            'class': 'form-control',
            'min': 2,
            'max': 4094
        })
    )
    
    gateway = forms.CharField(
        label="业务网关",
        max_length=64,
        widget=forms.TextInput(attrs={
            'placeholder': '例如：240C:C901:A:A::1/64',
            'class': 'form-control'
        })
    )
    
    dhcp_relay = forms.CharField(
        label="DHCP服务器中继地址",
        max_length=64,
        widget=forms.TextInput(attrs={
            'placeholder': '例如：2001:250:6c00:3:8241:26ff:fe5f:ee2e',
            'class': 'form-control'
        })
    )

    class Meta:
        model = models.IPv6Config
        fields = ["admin_name", "vlan_id", "gateway", "business_type", "dhcp_relay"]

    def clean_vlan_id(self):
        """ 校验VLAN范围 """
        vlan_id = self.cleaned_data.get('vlan_id')
        if vlan_id is None:
            raise ValidationError("VLAN不能为空")
        if not (2 <= vlan_id <= 4094):
            raise ValidationError("请输入正确的VLAN(2-4094)")
        return vlan_id

    def clean_gateway(self):
        """ 校验业务网关格式 """
        gateway = self.cleaned_data.get('gateway')
        if not gateway:
            raise ValidationError("业务网关不能为空")
        
        # 检查是否以::1/64结尾
        if not gateway.endswith('::1/64'):
            raise ValidationError("格式错误请重新输入")
        
        # 基本的IPv6格式检查
        try:
            # 移除/64后缀进行IPv6格式检查
            ipv6_part = gateway.replace('/64', '')
            import ipaddress
            ipaddress.IPv6Address(ipv6_part)
        except:
            raise ValidationError("格式错误请重新输入")
        
        return gateway


class IPv6ConfigEditModelForm(IPv6ConfigModelForm):
    """ IPv6地址配置编辑表单 """
    
    class Meta:
        model = models.IPv6Config
        fields = ["admin_name", "vlan_id", "gateway", "business_type", "dhcp_relay"]

    def clean_vlan_id(self):
        """ 校验VLAN范围 """
        vlan_id = self.cleaned_data.get('vlan_id')
        if vlan_id is None:
            raise ValidationError("VLAN不能为空")
        if not (2 <= vlan_id <= 4094):
            raise ValidationError("请输入正确的VLAN(2-4094)")
        
        return vlan_id


class ACLAccessRuleModelForm(BootStrapModelForm):
    """ ACL策略矩阵 - 业务类型互访规则表单 """
    
    class Meta:
        model = models.ACLAccessRule
        fields = ["source_business_type", "target_business_type"]
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 设置字段属性
        self.fields['source_business_type'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': '请选择业务类型'
        })
        self.fields['target_business_type'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': '请选择被访问业务类型'
        })
    
    def clean(self):
        """ 检查是否重复规则 """
        cleaned_data = super().clean()
        source_type = cleaned_data.get('source_business_type')
        target_type = cleaned_data.get('target_business_type')
        
        if source_type and target_type:
            # 检查是否已存在相同的规则
            existing = models.ACLAccessRule.objects.filter(
                source_business_type=source_type,
                target_business_type=target_type
            )
            # 编辑时排除自身
            if self.instance and self.instance.pk:
                existing = existing.exclude(pk=self.instance.pk)
            
            if existing.exists():
                source_display = dict(models.BUSINESS_TYPE_CHOICES).get(source_type, source_type)
                target_display = dict(models.BUSINESS_TYPE_CHOICES).get(target_type, target_type)
                raise ValidationError(f"规则 '{source_display} -> {target_display}' 已存在")
        
        return cleaned_data
