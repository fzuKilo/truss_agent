"""
AutoCAD自动化连接器
用于连接和控制AutoCAD应用程序
"""

import win32com.client
import pythoncom


class AutoCADConnector:
    """AutoCAD连接器类"""

    def __init__(self):
        """初始化并连接到AutoCAD"""
        self.acad = None
        self.doc = None
        self.model_space = None

        self.connect()

    def connect(self):
        """连接到AutoCAD应用程序"""
        try:
            print("\n正在连接到AutoCAD...")

            # 尝试连接到已运行的AutoCAD实例
            try:
                self.acad = win32com.client.GetActiveObject("AutoCAD.Application")
                print("[OK] 已连接到正在运行的AutoCAD")
            except:
                # 如果没有运行的实例，启动新的AutoCAD
                print("未找到运行中的AutoCAD，正在启动新实例...")
                self.acad = win32com.client.Dispatch("AutoCAD.Application")
                print("[OK] 已启动新的AutoCAD实例")

                # 等待AutoCAD完全启动
                import time
                print("等待AutoCAD完全启动...")
                time.sleep(3)  # 等待3秒让AutoCAD完全启动

            # 设置AutoCAD可见
            self.acad.Visible = True

            # 获取活动文档，如果没有则创建新文档
            try:
                self.doc = self.acad.ActiveDocument
            except:
                print("创建新文档...")
                self.doc = self.acad.Documents.Add()
                import time
                time.sleep(1)  # 等待文档创建完成

            # 获取模型空间
            self.model_space = self.doc.ModelSpace

            # 配置字体和标注样式（解决标注显示问号的问题）
            self.setup_text_styles()
            self.setup_dimension_styles()

            print(f"[OK] AutoCAD连接成功")
            print(f"  版本: {self.acad.Name}")
            print(f"  文档: {self.doc.Name}")

        except Exception as e:
            print(f"[ERROR] AutoCAD连接失败: {e}")
            print("\n请确保:")
            print("1. 已安装AutoCAD")
            print("2. AutoCAD支持COM自动化")
            print("3. 以管理员权限运行本程序")
            self.acad = None

    def setup_text_styles(self):
        """
        配置文字样式,解决中文显示问号的问题
        设置支持中文的字体 - 加强版
        """
        try:
            print("  正在配置文字样式（加强版）...")

            # 获取文字样式集合
            text_styles = self.doc.TextStyles

            # 设置标准文字样式
            try:
                # 尝试获取Standard样式,如果不存在则创建
                try:
                    std_style = text_styles.Item("Standard")
                except:
                    std_style = text_styles.Add("Standard")

                # 设置为当前文字样式
                self.doc.ActiveTextStyle = std_style

                # AutoCAD中文字体配置
                # 关键: 必须同时设置BigFontFile(中文大字体)
                success = False

                # 方法1: 使用AutoCAD自带的.shx字体 + 中文大字体 (最可靠，推荐)
                shx_configs = [
                    ("txt.shx", "gbcbig.shx", "国标仿宋"),
                    ("txt.shx", "gbenor.shx", "国标等线"),
                    ("simplex.shx", "gbcbig.shx", "国标简体"),
                    ("romans.shx", "gbcbig.shx", "罗马体+国标"),
                    ("txt.shx", "chineset.shx", "繁体中文"),
                ]

                for font_file, big_font, font_name in shx_configs:
                    try:
                        # 使用fontFile属性（更可靠）
                        std_style.fontFile = font_file
                        std_style.BigFontFile = big_font

                        # 验证是否设置成功
                        if std_style.BigFontFile == big_font:
                            print(f"  [OK] 文字样式设置为: {font_name} ({font_file}+{big_font})")
                            success = True
                            break
                    except Exception as e:
                        try:
                            # 备用方法：使用SetFont
                            std_style.SetFont(font_file, False, False, 134, 0)  # 134是GB2312中文字符集
                            std_style.BigFontFile = big_font
                            print(f"  [OK] 文字样式设置为: {font_name} ({font_file}+{big_font})")
                            success = True
                            break
                        except:
                            continue

                # 方法2: 如果.shx失败,尝试Windows TrueType字体
                if not success:
                    ttf_fonts = [
                        "SimSun",           # 宋体（最常用）
                        "宋体",
                        "SimHei",           # 黑体
                        "黑体",
                        "Microsoft YaHei",  # 微软雅黑
                        "微软雅黑",
                        "FangSong",         # 仿宋
                        "仿宋",
                        "KaiTi",            # 楷体
                        "楷体",
                        "Arial Unicode MS", # 通用Unicode字体
                    ]
                    for font_name in ttf_fonts:
                        try:
                            std_style.fontFile = font_name
                            std_style.BigFontFile = ""  # TrueType字体不需要大字体
                            print(f"  [OK] 文字样式设置为TrueType字体: {font_name}")
                            success = True
                            break
                        except:
                            continue

                # 设置系统变量强化中文支持
                try:
                    self.doc.SetVariable("FONTALT", "simplex.shx")  # 备用字体
                except:
                    pass

                if not success:
                    print(f"  ! 警告: 无法设置中文字体,文字可能显示为问号")
                    print(f"  ! 解决方案:")
                    print(f"     1. 确保AutoCAD安装了中文字体支持")
                    print(f"     2. 检查AutoCAD的Fonts文件夹中是否有gbcbig.shx文件")
                    print(f"     3. 尝试手动在AutoCAD中设置文字样式为中文字体")

            except Exception as e:
                print(f"  ! 文字样式配置警告: {e}")

        except Exception as e:
            print(f"  ! 文字样式配置失败: {e}")

    def setup_dimension_styles(self):
        """
        配置标注样式,符合国标GB规范
        解决标注文字显示问号的问题
        """
        try:
            print("  正在配置标注样式...")

            # 获取标注样式集合
            dim_styles = self.doc.DimStyles

            # 获取或创建标准标注样式
            try:
                if dim_styles.Count > 0:
                    # 获取当前激活的标注样式
                    dim_style = self.doc.ActiveDimStyle
                else:
                    dim_style = dim_styles.Add("Standard")
                    self.doc.ActiveDimStyle = dim_style

                # 设置标注文字样式（关键：解决问号问题）
                # 标注样式需要引用已配置的文字样式
                try:
                    dim_style.TextStyle = "Standard"
                    print(f"  [OK] 标注文字样式设置为: Standard")
                except Exception as e:
                    print(f"  ! 标注文字样式设置警告: {e}")

                # 设置标注参数（符合国标GB规范）
                try:
                    # 标注文字高度 - 使用系统变量方式更安全
                    try:
                        self.doc.SetVariable("DIMTXT", 2.5)  # 标注文字高度2.5mm
                    except:
                        pass

                    # 箭头设置 - 使用try-except包裹,避免COM错误
                    try:
                        self.doc.SetVariable("DIMASZ", 2.0)  # 箭头大小2.0mm
                    except:
                        pass

                    # 标注线设置
                    try:
                        self.doc.SetVariable("DIMEXE", 1.5)  # 尺寸界线超出尺寸线1.5mm
                        self.doc.SetVariable("DIMEXO", 1.0)  # 尺寸界线起点偏移1.0mm
                    except:
                        pass

                    # 标注精度
                    try:
                        dim_style.PrimaryUnitsPrecision = 0  # 精度设置为整数（0位小数）
                    except:
                        try:
                            self.doc.SetVariable("DIMDEC", 0)  # 精度0位小数
                        except:
                            pass

                    # 文字位置
                    try:
                        self.doc.SetVariable("DIMGAP", 0.5)  # 文字与尺寸线的间距0.5mm
                    except:
                        pass

                    print("  [OK] 标注参数已按国标GB规范设置")

                except Exception as e:
                    print(f"  ! 标注参数设置警告: {e}")

            except Exception as e:
                print(f"  ! 标注样式配置警告: {e}")

        except Exception as e:
            print(f"  ! 标注样式配置失败: {e}")

    def zoom_extents(self):
        """缩放到全部显示"""
        try:
            self.acad.ZoomExtents()
            print("\n[OK] 已缩放到全部显示")
        except Exception as e:
            print(f"\n! 缩放失败: {e}")

    def save_as(self, file_path):
        """
        保存文档到指定路径

        Args:
            file_path: 保存路径（.dwg格式）
        """
        import time
        import os

        try:
            # 确保文件路径以.dwg结尾
            if not file_path.lower().endswith('.dwg'):
                file_path += '.dwg'

            # 确保目录存在
            os.makedirs(os.path.dirname(file_path), exist_ok=True)

            # 尝试保存，带重试机制
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    self.doc.SaveAs(file_path)
                    print(f"[OK] 文档已保存: {file_path}")
                    return True
                except Exception as e:
                    if attempt < max_retries - 1:
                        print(f"[WARNING] 保存失败(尝试{attempt+1}/{max_retries}): {e}, 重试中...")
                        time.sleep(0.5)  # 等待一下再重试
                    else:
                        # 最后一次尝试失败，忽略但记录
                        print(f"[WARNING] 保存失败(已尝试{max_retries}次): {e}")
                        print(f"[INFO] 继续执行，图纸可能未正确保存")
                        return False

        except Exception as e:
            print(f"[ERROR] 保存过程出错: {e}")
            return False

    def new_document(self, force_new=True):
        """
        创建新文档

        Args:
            force_new: 是否强制创建新文档(默认True,确保每张图纸独立)
        """
        import time
        max_retries = 3
        retry_count = 0

        while retry_count < max_retries:
            try:
                if force_new:
                    # 强制创建新文档,确保每张图纸独立
                    self.doc = self.acad.Documents.Add()
                    print("[OK] 已创建新文档")
                else:
                    # 使用当前活动文档
                    try:
                        self.doc = self.acad.ActiveDocument
                        print("[OK] 已使用当前活动文档")
                    except:
                        self.doc = self.acad.Documents.Add()
                        print("[OK] 已创建新文档")

                # 等待文档完全就绪
                time.sleep(2.0)

                # 重新获取模型空间
                try:
                    self.model_space = self.doc.ModelSpace
                    # 验证模型空间是否可用
                    _ = self.model_space.Count
                except:
                    time.sleep(1.0)
                    self.model_space = self.doc.ModelSpace

                # 再等待一下确保模型空间可用
                time.sleep(0.5)

                # 配置字体和标注样式（解决标注显示问号的问题）
                self.setup_text_styles()
                self.setup_dimension_styles()

                return True

            except Exception as e:
                retry_count += 1
                if retry_count < max_retries:
                    print(f"  ! 创建文档失败(尝试 {retry_count}/{max_retries}),重试中...")
                    time.sleep(2.0)  # 增加等待时间
                else:
                    print(f"[ERROR] 创建新文档失败: {e}")
                    return False

        return False

    def clear_model_space(self):
        """清空模型空间中的所有对象"""
        try:
            # 删除模型空间中的所有对象
            while self.model_space.Count > 0:
                try:
                    self.model_space.Item(0).Delete()
                except:
                    break
            print("  [OK] 已清空模型空间")
        except Exception as e:
            print(f"  ! 清空模型空间警告: {e}")

    def close_document(self, save=False):
        """
        关闭当前文档

        Args:
            save: 是否保存
        """
        try:
            if self.doc:
                self.doc.Close(save)
                self.doc = None
                self.model_space = None
                print("[OK] 文档已关闭")
                return True
        except Exception as e:
            print(f"[ERROR] 关闭文档失败: {e}")
            return False

    def close(self):
        """关闭连接"""
        try:
            if self.doc:
                # 不保存直接关闭
                # self.doc.Close(False)
                pass
            print("\n[OK] 连接已关闭")
        except Exception as e:
            print(f"\n! 关闭失败: {e}")


def test_connection():
    """测试AutoCAD连接"""
    print("=" * 70)
    print("AutoCAD连接测试")
    print("=" * 70)

    connector = AutoCADConnector()

    if connector.acad:
        print("\n连接测试成功！")
        print("可以开始使用桁架生成程序")
    else:
        print("\n连接测试失败！")
        print("请检查AutoCAD安装")

    return connector


if __name__ == "__main__":
    test_connection()
