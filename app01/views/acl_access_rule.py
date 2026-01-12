from django.shortcuts import render, redirect
from django.contrib import messages
from django.db import IntegrityError
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import logging
from app01 import models
from app01.utils.pagination import Pagination
from app01.utils.form import ACLAccessRuleModelForm
from app01.utils.acl_api import add_acl_rule, delete_acl_rule

logger = logging.getLogger(__name__)


def acl_access_rule_list(request):
    """ ACL策略矩阵列表 """
    # 权限检查
    if not request.session.get("info"):
        return redirect('/login/')

    queryset = models.ACLAccessRule.objects.all().order_by('-create_time')

    page_object = Pagination(request, queryset, page_size=10)

    context = {
        "queryset": page_object.page_queryset,  # 分页后的数据
        "page_string": page_object.html()  # 页码
    }
    return render(request, 'acl_access_rule_list.html', context)


def acl_access_rule_add(request):
    """ 添加ACL访问规则 """
    # 权限检查
    if not request.session.get("info"):
        return redirect('/login/')

    title = "新建互访规则"
    if request.method == "GET":
        form = ACLAccessRuleModelForm()
        return render(request, 'acl_access_rule_add.html', {"form": form, "title": title})

    form = ACLAccessRuleModelForm(data=request.POST)
    if form.is_valid():
        try:
            # 保存规则到数据库
            acl_rule = form.save()
            
            # 调用外部API
            print(f"DEBUG 视图函数: 准备调用API，业务类型={acl_rule.source_business_type}, 被访问业务类型={acl_rule.target_business_type}")
            api_result = add_acl_rule(
                acl_rule.source_business_type,
                acl_rule.target_business_type
            )
            print(f"DEBUG 视图函数: API调用结果={api_result}")
            
            # 根据API调用结果显示消息
            if api_result['success']:
                print(f"DEBUG 视图函数: 显示成功消息=成功！")
                messages.success(request, " ")
            else:
                print(f"DEBUG 视图函数: 显示警告消息=失败！")
                messages.warning(request, " ")
            
            return redirect('/acl/access/rule/list/')
            
        except IntegrityError:
            messages.error(request, "该访问规则已存在，请勿重复添加！")
    else:
        # 表单验证失败
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(request, f"{field}: {error}")
    
    return render(request, 'acl_access_rule_add.html', {"form": form, "title": title})


def acl_access_rule_delete(request, nid):
    """ 删除ACL访问规则 """
    # 权限检查
    if not request.session.get("info"):
        return redirect('/login/')

    rule = models.ACLAccessRule.objects.filter(id=nid).first()
    if rule:
        # 先调用外部API删除规则
        print(f"DEBUG 删除视图: 准备删除规则，业务类型={rule.source_business_type}, 被访问业务类型={rule.target_business_type}")
        api_result = delete_acl_rule(
            rule.source_business_type,
            rule.target_business_type
        )
        print(f"DEBUG 删除视图: API删除结果={api_result}")
        
        # 无论API调用结果如何，都删除数据库中的记录
        rule.delete()
        
        # 根据API调用结果显示消息
        if api_result['success']:
            print(f"DEBUG 删除视图: 显示成功消息=成功！")
            messages.success(request, " ")
        else:
            print(f"DEBUG 删除视图: 显示警告消息=失败！")
            messages.warning(request, " ")
    else:
        messages.error(request, "访问规则不存在！")
    
    return redirect('/acl/access/rule/list/')


@csrf_exempt
def acl_access_rule_callback(request):
    """
    接收外部API的回调
    
    预期的回调数据格式:
    {
        "success": true/false,
        "message": "操作结果描述",
        "source_business_type": "door_lock",
        "target_business_type": "monitor", 
        "status": "add/delete",
        "timestamp": "2024-01-01T12:00:00Z"  # 可选
    }
    """
    # 检查HTTP方法
    if request.method != 'POST':
        logger.warning(f"收到非POST请求到ACL回调URL: {request.method}")
        return JsonResponse({'success': False, 'message': '只接受POST请求'}, status=405)

    try:
        # 解析JSON数据
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            # 如果不是JSON格式，尝试从POST数据获取
            data = request.POST.dict()
        
        print(f"DEBUG ACL回调: 收到回调数据={data}")
        logger.info(f"收到ACL回调: {data}")
        
        # 验证必要字段
        required_fields = ['success', 'message', 'source_business_type', 'target_business_type', 'status']
        for field in required_fields:
            if field not in data:
                logger.error(f"回调数据缺少必要字段: {field}")
                return JsonResponse({
                    'status': 'error',
                    'message': f'缺少必要字段: {field}'
                }, status=400)
        
        # 提取回调信息
        success = data.get('success')
        message = data.get('message', '')
        source_business_type = data.get('source_business_type')
        target_business_type = data.get('target_business_type')
        action = data.get('status')  # add 或 delete
        timestamp = data.get('timestamp', '')
        
        # 获取业务类型的中文名称
        business_choices_dict = dict(models.BUSINESS_TYPE_CHOICES)
        source_name = business_choices_dict.get(source_business_type, source_business_type)
        target_name = business_choices_dict.get(target_business_type, target_business_type)
        
        # 构造日志信息
        action_name = "添加" if action == "add" else "删除"
        rule_desc = f"{source_name} -> {target_name}"
        
        if success:
            log_message = f"ACL规则{action_name}成功: {rule_desc}, 回调消息: {message}"
            logger.info(log_message)
            print(f"DEBUG ACL回调: 成功处理 - {log_message}")
        else:
            log_message = f"ACL规则{action_name}失败: {rule_desc}, 失败原因: {message}"
            logger.error(log_message)
            print(f"DEBUG ACL回调: 失败处理 - {log_message}")
        
        # 这里可以根据需要将回调结果保存到数据库
        # 或者发送通知给管理员等
        
        # 返回成功响应给外部API
        response_data = {
            'status': 'success',
            'message': '回调处理成功',
            'received_at': timestamp or 'unknown'
        }
        print(f"DEBUG ACL回调: 返回给外部API的响应={response_data}")
        return JsonResponse(response_data)
        
    except json.JSONDecodeError:
        logger.error("回调数据JSON格式错误")
        return JsonResponse({
            'status': 'error',
            'message': 'JSON格式错误'
        }, status=400)
        
    except Exception as e:
        logger.error(f"处理ACL回调时发生错误: {e}")
        return JsonResponse({
            'status': 'error',
            'message': f'服务器内部错误: {str(e)}'
        }, status=500)
