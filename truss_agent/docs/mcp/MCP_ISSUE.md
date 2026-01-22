# MCP连接问题记录

## 问题概述

**发现时间**: 2025-11-08
**影响范围**: MCP服务器连接功能 (Phase 4A)
**严重程度**: 中等 (不影响核心工作流)
**状态**: 已知问题，暂时搁置

---

## 问题描述

在尝试连接MCP服务器时，客户端与服务器之间的stdio通信出现阻塞，导致session初始化超时。

### 具体表现

1. **症状**: `session.initialize()` 调用超时 (10秒)
2. **错误**: `anyio.BrokenResourceError` 在 `stdout_reader` 任务中
3. **根本原因**: MCP 1.21.0 库的 `stdio_client` 在Windows环境下存在异步流管理bug

### 错误堆栈

```python
ExceptionGroup: unhandled errors in a TaskGroup (1 sub-exception)
  +-+---------------- 1 ----------------
    | anyio.BrokenResourceError
    | File "mcp\client\stdio\__init__.py", line 162, in stdout_reader
    |     await read_stream_writer.send(session_message)
    | File "anyio\streams\memory.py", line 256, in send
    |     raise BrokenResourceError from None
    +------------------------------------
```

---

## 技术分析

### 问题定位

通过调试发现，服务器实际上**已经成功响应**了初始化请求：

```python
waiting_senders=OrderedDict({
    <Event>: SessionMessage(
        message=JSONRPCResponse(
            jsonrpc='2.0',
            id=0,
            result={
                'protocolVersion': '2025-06-18',
                'capabilities': {'experimental': {}, 'tools': {'listChanged': False}},
                'serverInfo': {'name': 'test-server', 'version': '1.21.0'}
            }
        )
    )
})
```

但响应消息卡在 `waiting_senders` 队列中，无法通过内存流传递到客户端。

### 根本原因

`anyio.MemoryObjectStream` 配置了 `max_buffer_size=0`，这种无缓冲配置在某些异步场景下会导致死锁：

- 发送方等待接收方准备好
- 接收方等待发送方发送
- 在超时取消的情况下，流被破坏

### 环境信息

- **操作系统**: Windows
- **Python**: 3.x (Anaconda)
- **MCP版本**: 1.21.0
- **依赖**: anyio, httpx, pydantic

---

## 测试记录

### 测试1: 简单连接测试
- **文件**: `test_mcp_simple.py`
- **结果**: 连接超时 (15秒)

### 测试2: 最小化直接连接
- **文件**: `test_mcp_minimal.py`
- **结果**: 确认服务器已响应，但客户端无法接收

### 测试3: 服务器独立运行
- **命令**: `python mcp_servers/test_server.py`
- **结果**: 服务器可正常启动，无错误

---

## 已尝试的修复

### 1. 添加超时保护

**修改**: `utils/mcp_client.py`
```python
# 在session.initialize()和session.list_tools()添加超时
await asyncio.wait_for(session.initialize(), timeout=10.0)
```

**结果**: 无效，仍然超时

### 2. 避免在context.__aenter__()使用wait_for

**原因**: 防止 "exit cancel scope in different task" 错误
**结果**: 修复了第一个错误，但暴露了底层的BrokenResourceError

### 3. 增加日志

**修改**: 添加详细的连接日志
**结果**: 确认了问题在session初始化阶段

---

## 解决方案

### 当前方案: 使用核心工作流 (不含MCP)

**状态**: ✅ 已实施

核心工作流 (Phase 1-3) 完全独立于MCP，已通过100%测试：
- NLU (DeepSeek): ✓
- 结构分析 (Ansys): ✓
- 双向优化: ✓
- CAD生成: ✓

MCP功能 (材料数据库、代码验证、荷载工况) 可使用本地fallback实现。

### 未来可选方案

#### 方案A: 等待MCP库更新

**优点**: 官方修复，最可靠
**缺点**: 时间不确定
**建议**: 关注 https://github.com/anthropics/mcp 的更新

#### 方案B: 降级MCP版本

```bash
pip install mcp==1.20.0
```

**风险**: 可能有其他兼容性问题
**建议**: 如果急需MCP功能可尝试

#### 方案C: 改用HTTP-based MCP

**修改**:
1. 服务器改为HTTP API
2. 客户端使用HTTP连接

**优点**: 绕过stdio问题
**缺点**: 需要重写服务器端代码
**工作量**: 中等

#### 方案D: 自定义RPC实现

**说明**: 不使用MCP库，自己实现简单的RPC
**优点**: 完全可控
**缺点**: 失去MCP标准化优势

---

## 影响评估

### ✅ 不受影响的功能

- 自然语言参数解析 (DeepSeek LLM)
- 结构分析 (Ansys APDL)
- 四级诊断系统
- 双向优化策略
- 经济性评估
- CAD图纸生成
- 完整工作流编排

### ⚠️ 受影响的功能 (Phase 4A)

- 材料数据库查询 (material_db) - 可用本地数据
- 代码规范验证 (code_validator) - 可用硬编码规则
- 荷载工况库 (load_cases) - 可用默认工况

**替代方案**: 所有MCP功能都已有本地fallback实现

---

## 开发建议

1. **优先级**: 低 (不阻塞主要功能)
2. **时机**: Phase 4B完成后再处理
3. **监控**: 定期检查MCP库更新
4. **文档**: 在用户文档中说明MCP为可选功能

---

## 相关文件

- `utils/mcp_client.py` - MCP客户端管理器
- `mcp_servers/test_server.py` - 测试服务器
- `test_mcp_simple.py` - 诊断脚本1
- `test_mcp_minimal.py` - 诊断脚本2
- `config.py` - MCP服务器配置

---

## 参考资料

- MCP官方文档: https://modelcontextprotocol.io/
- MCP Python SDK: https://github.com/anthropics/mcp
- Related issue: anyio内存流在Windows下的已知问题

---

**记录人**: Claude
**最后更新**: 2025-11-08
**下次审查**: Phase 4B完成后
