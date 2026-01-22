# Phase 4: MCP集成方案

## 文档信息
- 创建时间: 2025-11-07
- 版本: v1.0
- 状态: 规划中

---

## 一、为什么在Phase 4引入MCP？

### 1.1 当前架构的局限性

**现有架构（Phase 1-3）**:
```
Truss Agent (本地)
├── AnsysTool (本地函数调用)
├── CADTool (本地COM调用)
└── LLM Client (直接API调用)
```

**局限性**:
- 工具耦合：工具与Agent代码紧密耦合
- 难以扩展：添加新工具需要修改核心代码
- 无法远程：工具必须在本地运行
- 复用困难：其他项目无法直接使用这些工具

### 1.2 MCP带来的优势

**MCP架构**:
```
Truss Agent (MCP客户端)
    ↓ (标准化协议)
MCP Server
├── Ansys Tool Server (可远程)
├── CAD Tool Server (可远程)
├── 材料数据库 Server (新增)
└── 规范验证 Server (新增)
```

**核心优势**:
1. ✅ **标准化接口**: 工具遵循统一协议
2. ✅ **解耦架构**: Agent与工具独立开发部署
3. ✅ **远程调用**: 工具可部署在不同机器
4. ✅ **易于扩展**: 无需修改Agent即可添加新工具
5. ✅ **工具复用**: 其他MCP兼容应用可直接使用
6. ✅ **多客户端**: 多个Agent同时使用同一工具

---

## 二、MCP集成技术方案

### 2.1 技术栈更新

**新增依赖**:
```txt
# MCP支持
langchain-mcp-adapters>=0.1.0  # LangChain MCP适配器
mcp>=1.0.0                     # MCP核心库
```

**保持现有**:
```txt
langgraph>=0.0.20
langchain>=0.1.0
# ... 其他现有依赖
```

### 2.2 架构演进方案

**方案A: 渐进式迁移（推荐）**

Phase 4.1: 混合架构
```
Truss Agent
├── [保留] AnsysTool (本地)
├── [保留] CADTool (本地)
├── [新增] MCP Client
│   ├── 材料数据库 MCP Server
│   ├── 规范验证 MCP Server
│   └── 天气数据 MCP Server (多工况)
```

Phase 4.2: 完全MCP化
```
Truss Agent (MCP Client)
    ↓
所有工具通过MCP服务器提供
├── Ansys Tool MCP Server
├── CAD Tool MCP Server
├── 材料数据库 MCP Server
└── 规范验证 MCP Server
```

**方案B: 激进式迁移**
- 直接将所有工具改为MCP服务器
- 风险较高，不推荐

**推荐方案A - 渐进式迁移**

---

## 三、具体实施步骤

### Task 4.1: MCP基础设施搭建

**目标**: 建立MCP客户端基础设施

**步骤**:

1. 安装MCP依赖
```bash
pip install langchain-mcp-adapters mcp
```

2. 创建MCP客户端管理器
```python
# utils/mcp_client.py
from langchain_mcp_adapters import MultiServerMCPClient

class MCPClientManager:
    def __init__(self):
        self.client = MultiServerMCPClient()

    async def connect_server(self, name, config):
        """连接MCP服务器"""
        await self.client.add_server(name, config)

    def get_tools(self):
        """获取所有MCP工具"""
        return self.client.list_tools()
```

3. 配置文件支持
```python
# config.py
MCP_SERVERS = {
    "material_db": {
        "type": "stdio",
        "command": "python",
        "args": ["mcp_servers/material_db_server.py"]
    },
    "code_validator": {
        "type": "http",
        "url": "http://localhost:8080/mcp"
    }
}
```

**验收标准**:
- MCP客户端成功启动
- 能够连接至少1个测试MCP服务器
- 工具发现和列表功能正常


### Task 4.2: 创建第一个MCP工具服务器

**目标**: 将材料数据库封装为MCP服务器

**为什么选材料数据库**:
- 功能独立，易于拆分
- 数据密集，适合远程调用
- 可复用性高（其他结构设计也需要）

**实现步骤**:

1. 创建材料数据库MCP服务器
```python
# mcp_servers/material_db_server.py
from mcp import Server, Tool

server = Server("material-database")

@server.tool()
def get_material_properties(material_name: str) -> dict:
    """
    获取材料属性

    Args:
        material_name: 材料名称，如'Q235', 'Q345'

    Returns:
        材料属性字典
    """
    materials = {
        "Q235": {
            "name": "Q235",
            "elastic_modulus": 206000,  # MPa
            "yield_strength": 235,      # MPa
            "density": 7850,            # kg/m³
            "poisson_ratio": 0.3
        },
        "Q345": {
            "name": "Q345",
            "elastic_modulus": 206000,
            "yield_strength": 345,
            "density": 7850,
            "poisson_ratio": 0.3
        }
    }
    return materials.get(material_name, {})

@server.tool()
def list_materials() -> list:
    """列出所有可用材料"""
    return ["Q235", "Q345", "Q390", "Q420"]

if __name__ == "__main__":
    server.run()
```

2. 在Agent中使用MCP工具
```python
# agents/nodes.py (更新)
from utils.mcp_client import MCPClientManager

async def get_material_data(material_name: str):
    """使用MCP获取材料数据"""
    mcp_client = MCPClientManager()
    await mcp_client.connect_server("material_db", MCP_SERVERS["material_db"])

    # 调用MCP工具
    result = await mcp_client.client.call_tool(
        "material_db",
        "get_material_properties",
        {"material_name": material_name}
    )
    return result
```

**验收标准**:
- 材料数据库MCP服务器正常运行
- Agent能通过MCP获取材料数据
- 响应时间 < 100ms


### Task 4.3: 规范验证MCP服务器

**目标**: 创建独立的设计规范验证服务

**功能**:
```python
# mcp_servers/code_validator_server.py
from mcp import Server, Tool

server = Server("code-validator")

@server.tool()
def validate_stress(stress: float, material_grade: str) -> dict:
    """
    验证应力是否满足规范

    Args:
        stress: 实际应力 (MPa)
        material_grade: 材料等级

    Returns:
        验证结果
    """
    # GB 50017-2017 钢结构设计标准
    allowable_stress = {
        "Q235": 215,
        "Q345": 310,
        "Q390": 350,
        "Q420": 380
    }

    allowed = allowable_stress.get(material_grade, 215)
    is_valid = stress <= allowed

    return {
        "is_valid": is_valid,
        "actual_stress": stress,
        "allowable_stress": allowed,
        "ratio": stress / allowed,
        "margin": allowed - stress,
        "code_reference": "GB 50017-2017 第4.2.1条"
    }

@server.tool()
def validate_deflection(deflection: float, span: float) -> dict:
    """
    验证挠度是否满足规范

    Args:
        deflection: 实际挠度 (mm)
        span: 跨度 (mm)

    Returns:
        验证结果
    """
    # GB 50017-2017: 挠度限值 L/250
    allowable = span / 250
    is_valid = deflection <= allowable

    return {
        "is_valid": is_valid,
        "actual_deflection": deflection,
        "allowable_deflection": allowable,
        "ratio": deflection / allowable,
        "code_reference": "GB 50017-2017 附录A"
    }
```

**验收标准**:
- 规范验证服务器正常运行
- 提供详细的规范引用
- 验证结果准确


### Task 4.4: Ansys和CAD工具MCP化（可选）

**目标**: 将现有工具封装为MCP服务器

**Ansys MCP服务器**:
```python
# mcp_servers/ansys_server.py
from mcp import Server, Tool
import sys
sys.path.append('../')
from tools.ansys_tool import AnsysAnalysisTool

server = Server("ansys-analysis")
ansys_tool = AnsysAnalysisTool()

@server.tool()
def analyze_truss(truss_params: dict) -> dict:
    """
    执行桁架结构分析

    Args:
        truss_params: 桁架参数

    Returns:
        分析结果
    """
    result = ansys_tool.run(truss_params)
    return result

if __name__ == "__main__":
    server.run()
```

**CAD MCP服务器**:
```python
# mcp_servers/cad_server.py
from mcp import Server, Tool
import sys
sys.path.append('../')
from tools.cad_tool import CADGenerationTool

server = Server("cad-generation")
cad_tool = CADGenerationTool()

@server.tool()
def generate_drawings(truss_params: dict) -> dict:
    """
    生成CAD图纸

    Args:
        truss_params: 桁架参数

    Returns:
        生成的图纸文件列表
    """
    result = cad_tool.run(truss_params)
    return result

if __name__ == "__main__":
    server.run()
```

**验收标准**:
- Ansys MCP服务器可正常调用
- CAD MCP服务器可正常调用
- 与现有功能完全兼容


### Task 4.5: 多工况支持MCP服务器

**目标**: 通过MCP提供多工况分析支持

**工况管理服务器**:
```python
# mcp_servers/load_case_server.py
from mcp import Server, Tool

server = Server("load-cases")

@server.tool()
def get_dead_load(structure_type: str, span: float) -> dict:
    """获取恒载"""
    # 根据结构类型和跨度计算恒载
    return {
        "load_type": "dead_load",
        "magnitude": 2.5,  # kN/m²
        "description": "屋面自重+结构自重"
    }

@server.tool()
def get_live_load(usage: str) -> dict:
    """获取活载"""
    live_loads = {
        "warehouse": 5.0,   # kN/m²
        "factory": 3.0,
        "office": 2.0
    }
    return {
        "load_type": "live_load",
        "magnitude": live_loads.get(usage, 3.0),
        "description": "使用荷载"
    }

@server.tool()
def get_wind_load(location: str, height: float) -> dict:
    """获取风荷载"""
    # 根据地区和高度查询风荷载
    # 可以集成天气API
    return {
        "load_type": "wind_load",
        "magnitude": 0.5,  # kN/m²
        "description": f"{location}地区50年基本风压"
    }

@server.tool()
def combine_load_cases(cases: list) -> list:
    """组合工况"""
    # 1.2恒载 + 1.4活载
    # 1.0恒载 + 1.4风载
    # etc.
    return [
        {"name": "组合1", "formula": "1.2D + 1.4L"},
        {"name": "组合2", "formula": "1.0D + 1.4W"}
    ]
```

**验收标准**:
- 支持恒载、活载、风载查询
- 支持工况组合
- 可扩展到更多工况类型

---

## 四、项目结构更新

### 4.1 新增文件结构

```
truss_agent/
├── agents/              # 保持不变
├── tools/               # 保持不变（兼容模式）
├── workflows/           # 保持不变
├── utils/
│   ├── llm_client.py   # 保持不变
│   └── mcp_client.py   # 新增：MCP客户端管理
├── mcp_servers/         # 新增：MCP服务器目录
│   ├── __init__.py
│   ├── material_db_server.py
│   ├── code_validator_server.py
│   ├── load_case_server.py
│   ├── ansys_server.py         # 可选
│   └── cad_server.py           # 可选
├── config.py            # 更新：添加MCP配置
├── main.py
└── requirements.txt     # 更新：添加MCP依赖
```

### 4.2 配置文件更新

```python
# config.py 新增部分

# ========== MCP配置 ==========
MCP_ENABLED = True  # 是否启用MCP

MCP_SERVERS = {
    # 材料数据库服务器
    "material_db": {
        "enabled": True,
        "type": "stdio",
        "command": "python",
        "args": ["mcp_servers/material_db_server.py"],
        "description": "材料属性查询服务"
    },

    # 规范验证服务器
    "code_validator": {
        "enabled": True,
        "type": "stdio",
        "command": "python",
        "args": ["mcp_servers/code_validator_server.py"],
        "description": "设计规范验证服务"
    },

    # 工况管理服务器
    "load_cases": {
        "enabled": True,
        "type": "stdio",
        "command": "python",
        "args": ["mcp_servers/load_case_server.py"],
        "description": "荷载工况管理服务"
    },

    # Ansys分析服务器（可选）
    "ansys": {
        "enabled": False,  # 默认使用本地工具
        "type": "http",
        "url": "http://localhost:8080/mcp",
        "description": "Ansys分析服务（可远程）"
    },

    # CAD生成服务器（可选）
    "cad": {
        "enabled": False,  # 默认使用本地工具
        "type": "http",
        "url": "http://localhost:8081/mcp",
        "description": "CAD生成服务（可远程）"
    }
}

# 兼容模式：当MCP服务器不可用时，回退到本地工具
MCP_FALLBACK_TO_LOCAL = True
```

---

## 五、优势与挑战

### 5.1 引入MCP的优势

**1. 架构优势**
- ✅ 解耦：Agent与工具独立演进
- ✅ 标准化：遵循行业标准协议
- ✅ 可扩展：无缝添加新工具

**2. 部署优势**
- ✅ 分布式：工具可部署在不同机器
- ✅ 负载均衡：多实例提高性能
- ✅ 资源隔离：工具失败不影响Agent

**3. 开发优势**
- ✅ 工具复用：其他项目可直接使用
- ✅ 独立测试：工具可单独测试
- ✅ 团队协作：不同团队开发不同工具

**4. 功能增强**
- ✅ 动态工具发现：运行时添加工具
- ✅ 版本管理：工具可独立升级
- ✅ 访问控制：细粒度权限管理

### 5.2 潜在挑战

**1. 技术挑战**
- ⚠️ 复杂度增加：需要管理多个服务进程
- ⚠️ 网络延迟：远程调用比本地调用慢
- ⚠️ 错误处理：需要处理服务器故障

**解决方案**:
- 采用渐进式迁移
- 保留本地工具作为备份
- 实现智能回退机制

**2. 运维挑战**
- ⚠️ 服务管理：需要启动多个MCP服务器
- ⚠️ 监控告警：需要监控服务健康
- ⚠️ 日志收集：分布式日志管理

**解决方案**:
- 使用Docker容器化部署
- 实现健康检查和自动重启
- 集中式日志管理

**3. 性能考量**
- ⚠️ 网络开销：IPC通信开销
- ⚠️ 序列化：数据序列化/反序列化

**解决方案**:
- 本地服务使用stdio通信（更快）
- 批量调用减少往返次数
- 缓存常用数据

---

## 六、开发时间估算

### Phase 4.1: MCP基础设施（3天）
- Day 1: MCP客户端搭建、测试连接
- Day 2: 材料数据库MCP服务器
- Day 3: 规范验证MCP服务器

### Phase 4.2: 多工况支持（2天）
- Day 4: 工况管理MCP服务器
- Day 5: 工况组合与集成测试

### Phase 4.3: 可选MCP化（3天）
- Day 6: Ansys工具MCP化
- Day 7: CAD工具MCP化
- Day 8: 完整测试与优化

### Phase 4.4: 文档与部署（1天）
- Day 9: 文档编写、部署指南

**总计**: 7-9天

---

## 七、兼容性保证

### 7.1 向后兼容策略

**原则**: Phase 1-3的所有功能继续可用

**实现**:
```python
# utils/tool_manager.py
class ToolManager:
    def __init__(self, use_mcp=True):
        self.use_mcp = use_mcp

    async def get_material_data(self, material_name):
        if self.use_mcp:
            # 使用MCP服务器
            return await self._get_from_mcp(material_name)
        else:
            # 使用本地数据
            return self._get_from_local(material_name)

    async def _get_from_mcp(self, material_name):
        try:
            result = await mcp_client.call_tool(...)
            return result
        except Exception:
            # MCP失败，回退到本地
            if MCP_FALLBACK_TO_LOCAL:
                return self._get_from_local(material_name)
            raise

    def _get_from_local(self, material_name):
        # 原有本地实现
        return {...}
```

### 7.2 迁移路径

**阶段1: 评估期**
- 保持现有架构不变
- 并行开发MCP服务器
- 小规模测试验证

**阶段2: 混合期**
- 新功能使用MCP
- 旧功能保持本地
- 逐步迁移

**阶段3: MCP主导期**
- 大部分功能通过MCP
- 保留关键本地工具
- 完善监控运维

**阶段4: 纯MCP（可选）**
- 所有工具MCP化
- 移除本地工具代码
- 完全分布式架构

---

## 八、推荐方案

### 8.1 Phase 4最终建议

**推荐: 混合架构**

```
Phase 4架构（推荐）
├── [本地] Ansys Tool (性能关键)
├── [本地] CAD Tool (依赖本地COM)
├── [MCP] 材料数据库 (易于分离)
├── [MCP] 规范验证 (易于复用)
└── [MCP] 工况管理 (新增功能)
```

**理由**:
1. 保持核心工具本地化，确保性能
2. 新功能使用MCP，体现架构先进性
3. 平衡复杂度和收益
4. 为未来完全MCP化铺路

### 8.2 实施优先级

**必做（核心价值）**:
1. ✅ Task 4.1: MCP基础设施
2. ✅ Task 4.2: 材料数据库MCP服务器
3. ✅ Task 4.3: 规范验证MCP服务器

**推荐做（增强功能）**:
4. ✅ Task 4.5: 多工况支持MCP服务器

**可选做（未来优化）**:
5. ⭕ Task 4.4: Ansys和CAD工具MCP化

---

## 九、总结

### 9.1 核心观点

1. **MCP是未来趋势**: 标准化工具接口是AI应用的发展方向
2. **渐进式最稳妥**: 不破坏现有功能的前提下引入新技术
3. **混合架构最实用**: 结合本地和远程工具的优势
4. **Phase 4是最佳时机**: 核心功能已完成，有充分时间探索

### 9.2 预期成果

**技术成果**:
- 建立完整的MCP基础设施
- 至少3个MCP工具服务器
- 100%向后兼容

**能力提升**:
- 支持多工况分析
- 更强的扩展能力
- 更好的工具复用

**项目价值**:
- 技术架构更先进
- 符合行业标准
- 易于团队协作

---

## 十、参考资源

- [LangChain MCP Adapters Documentation](https://docs.langchain.com/oss/python/langchain/mcp)
- [Model Context Protocol Specification](https://modelcontextprotocol.io/)
- [MCP GitHub Examples](https://github.com/modelcontextprotocol)
- [Building MCP Servers with Python](https://modelcontextprotocol.io/docs/server/python)

---

**文档版本**: v1.0
**创建时间**: 2025-11-07
**作者**: Claude & Lin
**状态**: 规划方案，待评审
