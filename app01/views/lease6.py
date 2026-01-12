from django.shortcuts import render
from django.utils import timezone
from app01 import models
from app01.utils.pagination import Pagination


def lease6_list(request):
    """ IPv6租约列表 """
    
    # 构造搜索
    search_data = request.GET.get('q', "")
    if search_data:
        # 支持按主机名搜索（IPv6地址为二进制字段，暂不支持搜索）
        from django.db.models import Q
        queryset = models.Lease6.objects.filter(Q(hostname__icontains=search_data)).order_by('-expire')
    else:
        queryset = models.Lease6.objects.all().order_by('-expire')

    # 分页
    page_object = Pagination(request, queryset)
    context = {
        'queryset': page_object.page_queryset,
        'page_string': page_object.html(),
        "search_data": search_data,
        'now': timezone.now()  # 添加当前时间用于模板中判断是否过期
    }
    return render(request, 'lease6_list.html', context)
