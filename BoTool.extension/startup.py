# -*- coding: utf-8 -*-
"""Mở cầu nối Claude khi Revit khởi động: máy chủ riêng chỉ nghe 127.0.0.1, từ chối khi đang tắt."""
from pyrevit import routes
from pyrevit.coreutils import envvars
from pyrevit.routes.server import server

import botool_mcp

api = routes.API('botool')


@api.route('/chay', methods=['POST'])
def chay(uiapp, request):
    return botool_mcp.handle(uiapp, 'chay', request.data)


@api.route('/lenh', methods=['POST'])
def lenh(uiapp, request):
    return botool_mcp.handle(uiapp, 'lenh', request.data)


@api.route('/viec', methods=['POST'])
def viec(uiapp, request):
    return botool_mcp.handle(uiapp, 'viec', request.data)


old = envvars.get_pyrevit_env_var('BOTOOL_SERVER')
if old:
    old.stop()
try:
    envvars.set_pyrevit_env_var('BOTOOL_SERVER', server.RoutesServer('127.0.0.1', botool_mcp.PORT))
    if botool_mcp.enabled():
        botool_mcp.set_enabled(True)  # token mới mỗi lần mở Revit
except Exception as err:
    print(u'BoTool MCP: không mở được cổng %d: %s' % (botool_mcp.PORT, err))
