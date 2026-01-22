;;;============================================================================
;;; Truss Design Plugin for AutoCAD - Version 2.0
;;; 桁架智能设计插件 - AutoLISP版本 v2.0
;;;
;;; 版本: 2.0 (Enhanced with Auto-Drawing)
;;; 日期: 2025-11-20
;;; 说明: 通过AutoCAD命令行直接调用AI桁架设计系统
;;;       v2.0新增: 自动绘制功能
;;;============================================================================

;;;----------------------------------------------------------------------------
;;; 全局配置
;;;----------------------------------------------------------------------------

;; 后端服务器地址
(setq *truss-backend-url* "http://127.0.0.1:8000")

;; 超时设置(秒)
(setq *truss-timeout* 300)

;; 插件版本
(setq *truss-plugin-version* "2.0.2-fixed")

;; 调试模式
(setq *truss-debug* nil)

;; v2.0.1新增: 自动路径检测功能（跨电脑兼容）
;; test_logs基础目录 - 使用相对路径自动计算
(defun truss-get-logs-dir (/ plugin-path plugin-dir project-root logs-dir temp-dir)
  ;; 尝试多种方法获取路径
  (setq plugin-path (findfile "truss_design_v2.lsp"))
  (setq temp-dir (strcat (getenv "TEMP") "\\truss_agent_logs"))

  (if plugin-path
    (progn
      ;; 方法1: 从插件文件位置推算项目根目录
      ;; 插件在: PROJECT_ROOT/CAD_Plugin_v2/truss_design_v2.lsp
      ;; 日志在: PROJECT_ROOT/truss_agent/output/test_logs
      (setq plugin-dir (vl-filename-directory plugin-path))
      (setq project-root (vl-filename-directory plugin-dir))
      (setq logs-dir (strcat project-root "\\truss_agent\\output\\test_logs"))

      ;; 检查路径是否存在
      (if (vl-file-directory-p logs-dir)
        logs-dir
        temp-dir
      )
    )
    ;; 如果找不到插件文件，使用Windows临时目录
    temp-dir
  )
)

;; 初始化日志目录（延迟初始化，避免加载时错误）
(setq *truss-logs-dir* nil)

;; 获取日志目录（延迟初始化版本）
(defun truss-ensure-logs-dir ()
  "确保日志目录已初始化"
  (if (not *truss-logs-dir*)
    (setq *truss-logs-dir* (truss-get-logs-dir))
  )
  *truss-logs-dir*
)


;;;----------------------------------------------------------------------------
;;; 工具函数
;;;----------------------------------------------------------------------------

;;; 打印消息
(defun truss-msg (msg)
  (princ (strcat "\n" msg))
  (princ)
)

;;; 打印错误
(defun truss-error (msg)
  (princ (strcat "\n[ERROR] " msg))
  (princ)
)

;;; 打印成功
(defun truss-ok (msg)
  (princ (strcat "\n[OK] " msg))
  (princ)
)

;;; 调试输出
(defun truss-debug (msg)
  (if *truss-debug*
    (princ (strcat "\n[DEBUG] " msg))
  )
  (princ)
)


;;;----------------------------------------------------------------------------
;;; HTTP通信模块
;;;----------------------------------------------------------------------------

;;; 创建WinHTTP对象
(defun truss-create-http (/ http-obj)
  (vl-load-com)
  (setq http-obj (vlax-create-object "WinHttp.WinHttpRequest.5.1"))
  (if http-obj
    http-obj
    (progn
      (princ "\n[ERROR] 无法创建HTTP对象")
      (princ "\n[INFO] 请确认Windows系统正常")
      nil
    )
  )
)

;;; 发送GET请求
(defun truss-http-get (url / http result)
  (setq http (truss-create-http))
  (if http
    (progn
      (truss-debug (strcat "GET: " url))
      (vlax-invoke-method http 'Open "GET" url :vlax-false)
      (vlax-invoke-method http 'SetTimeouts 5000 5000 (* *truss-timeout* 1000) (* *truss-timeout* 1000))
      (vlax-invoke-method http 'Send)
      (setq result (vlax-get-property http 'ResponseText))
      (vlax-release-object http)
      result
    )
    nil
  )
)

;;; 发送POST请求
(defun truss-http-post (url json-data / http result)
  (setq http (truss-create-http))
  (if http
    (progn
      (truss-debug (strcat "POST: " url))
      (truss-debug (strcat "DATA: " json-data))
      (vlax-invoke-method http 'Open "POST" url :vlax-false)
      (vlax-invoke-method http 'SetRequestHeader "Content-Type" "application/json")
      (vlax-invoke-method http 'SetTimeouts 5000 5000 (* *truss-timeout* 1000) (* *truss-timeout* 1000))
      (vlax-invoke-method http 'Send json-data)
      (setq result (vlax-get-property http 'ResponseText))
      (vlax-release-object http)
      result
    )
    nil
  )
)


;;;----------------------------------------------------------------------------
;;; JSON处理模块 (简化版)
;;;----------------------------------------------------------------------------

;;; 从JSON字符串中提取值 (简单解析)
;;; 注意: 这是简化版JSON解析，适用于基本结构
(defun truss-json-get (json-str key / start-pos end-pos value)
  (setq key-pattern (strcat "\"" key "\""))
  (setq start-pos (vl-string-search key-pattern json-str))

  (if start-pos
    (progn
      ;; 找到冒号后的值
      (setq start-pos (vl-string-search ":" json-str start-pos))
      (if start-pos
        (progn
          (setq start-pos (+ start-pos 1))
          ;; 跳过空格
          (while (and (< start-pos (strlen json-str))
                     (= (substr json-str (+ start-pos 1) 1) " "))
            (setq start-pos (+ start-pos 1))
          )

          ;; 判断值类型
          (setq first-char (substr json-str (+ start-pos 1) 1))
          (cond
            ;; 字符串值
            ((= first-char (chr 34))
             (setq start-pos (+ start-pos 1))
             (setq end-pos (vl-string-search (chr 34) json-str start-pos))
             (if end-pos
               (substr json-str (+ start-pos 1) (- end-pos start-pos))
               nil
             )
            )
            ;; 数字或布尔值
            ((or (= first-char "t") (= first-char "f")
                 (and (>= (ascii first-char) 48) (<= (ascii first-char) 57)))
             (setq end-pos start-pos)
             (while (and (< end-pos (strlen json-str))
                        (not (member (substr json-str (+ end-pos 2) 1) (list "," "}" "]" " " "\n"))))
               (setq end-pos (+ end-pos 1))
             )
             (substr json-str (+ start-pos 1) (+ (- end-pos start-pos) 1))
            )
            (t nil)
          )
        )
        nil
      )
    )
    nil
  )
)

;;; 从JSON提取数组长度
(defun truss-json-array-count (json-str key / array-str count)
  (setq array-str (truss-json-get-raw json-str key))
  (if array-str
    (progn
      (setq count 0)
      (setq pos 0)
      (while (setq pos (vl-string-search "{" array-str (+ pos 1)))
        (setq count (+ count 1))
      )
      count
    )
    0
  )
)

;;; 获取JSON原始值(包括对象和数组)
(defun truss-json-get-raw (json-str key / start-pos colon-pos bracket-count brace-count end-pos)
  (setq key-pattern (strcat "\"" key "\""))
  (setq start-pos (vl-string-search key-pattern json-str))

  (if start-pos
    (progn
      (setq colon-pos (vl-string-search ":" json-str start-pos))
      (if colon-pos
        (progn
          (setq start-pos (+ colon-pos 1))
          ;; 跳过空格
          (while (and (< start-pos (strlen json-str))
                     (= (substr json-str (+ start-pos 1) 1) " "))
            (setq start-pos (+ start-pos 1))
          )

          (setq first-char (substr json-str (+ start-pos 1) 1))
          (cond
            ;; 数组
            ((= first-char "[")
             (setq bracket-count 1)
             (setq end-pos start-pos)
             (while (and (< end-pos (strlen json-str)) (> bracket-count 0))
               (setq end-pos (+ end-pos 1))
               (setq char (substr json-str (+ end-pos 1) 1))
               (cond
                 ((= char "[") (setq bracket-count (+ bracket-count 1)))
                 ((= char "]") (setq bracket-count (- bracket-count 1)))
               )
             )
             (substr json-str (+ start-pos 1) (+ (- end-pos start-pos) 1))
            )
            ;; 对象
            ((= first-char "{")
             (setq brace-count 1)
             (setq end-pos start-pos)
             (while (and (< end-pos (strlen json-str)) (> brace-count 0))
               (setq end-pos (+ end-pos 1))
               (setq char (substr json-str (+ end-pos 1) 1))
               (cond
                 ((= char "{") (setq brace-count (+ brace-count 1)))
                 ((= char "}") (setq brace-count (- brace-count 1)))
               )
             )
             (substr json-str (+ start-pos 1) (+ (- end-pos start-pos) 1))
            )
            (t nil)
          )
        )
        nil
      )
    )
    nil
  )
)


;;;----------------------------------------------------------------------------
;;; 后端通信函数
;;;----------------------------------------------------------------------------

;;; 检查后端健康状态
(defun truss-check-backend (/ url response status)
  (truss-msg "正在检查后端服务...")
  (setq url (strcat *truss-backend-url* "/health"))
  (setq response (truss-http-get url))

  (if response
    (progn
      (setq status (truss-json-get response "status"))
      (if (= status "healthy")
        (progn
          (truss-ok "后端服务运行正常")
          T
        )
        (progn
          (truss-error "后端服务状态异常")
          nil
        )
      )
    )
    (progn
      (truss-error "无法连接到后端服务")
      (truss-error (strcat "请确保后端已启动: " *truss-backend-url*))
      nil
    )
  )
)

;;; 调用设计API
(defun truss-call-design-api (query mode / url json-data response)
  (truss-msg "正在调用AI设计后端...")
  (truss-msg "这可能需要1-3分钟，请耐心等待...")

  (setq url (strcat *truss-backend-url* "/api/design/run"))

  ;; 构建JSON请求
  (setq json-data
    (strcat
      "{"
      "\"query\":\"" query "\","
      "\"mode\":\"" mode "\""
      "}"
    )
  )

  (setq response (truss-http-post url json-data))
  response
)


;;;----------------------------------------------------------------------------
;;; CAD绘制函数
;;;----------------------------------------------------------------------------

;;; 创建图层
(defun truss-create-layer (layer-name color-index / layer-obj)
  (if (not (tblsearch "LAYER" layer-name))
    (progn
      (command "._LAYER" "_M" layer-name "_C" color-index layer-name "")
      (truss-debug (strcat "创建图层: " layer-name))
    )
  )
)

;;; 设置当前图层
(defun truss-set-layer (layer-name)
  (command "._LAYER" "_S" layer-name "")
)

;;; 绘制圆(节点)
(defun truss-draw-node (x y z node-id / pt)
  (setq pt (list x y z))
  (command "._CIRCLE" pt 100.0)

  ;; 添加节点编号
  (setq text-pt (list (+ x 200.0) y z))
  (command "._TEXT" text-pt 150.0 0 (strcat "N" (itoa node-id)))
)

;;; 绘制直线(杆件)
(defun truss-draw-member (x1 y1 z1 x2 y2 z2)
  (command "._LINE" (list x1 y1 z1) (list x2 y2 z2) "")
)

;;; 解析并绘制桁架
(defun truss-draw-geometry (geometry-json / nodes-json members-json
                             node-count member-count i
                             node-data x y z node-id
                             member-data start-id end-id
                             start-node end-node)

  (truss-msg "正在绘制桁架结构...")

  ;; 创建图层
  (truss-create-layer "Truss-Nodes" "1")     ;; 红色
  (truss-create-layer "Truss-Members" "3")   ;; 绿色

  ;; 获取节点和杆件数据
  (setq nodes-json (truss-json-get-raw geometry-json "nodes"))
  (setq members-json (truss-json-get-raw geometry-json "members"))

  ;; 这里使用简化的手动解析方法
  ;; 实际项目中建议使用更完善的JSON解析库

  (truss-msg "提示: 由于LISP的JSON解析限制,绘制功能需要Python辅助")
  (truss-msg "请使用Python工具查看完整结果,或等待增强版插件")

  ;; 返回成功标志
  T
)


;;;----------------------------------------------------------------------------
;;; 主命令函数
;;;----------------------------------------------------------------------------

;;; 主设计命令
(defun c:TRUSSDESIGN (/ query response status message geometry summary node-count member-count)
  ;; FIX: Load COM library
  (vl-load-com)

  (princ "\n")
  (princ "\n=========================================================")
  (princ "\n  Truss Design - 桁架智能设计")
  (princ "\n=========================================================")

  ;; 步骤1: 检查后端
  (if (not (truss-check-backend))
    (progn
      (truss-error "后端服务未运行,请先启动后端")
      (truss-msg "启动方法: 运行 truss_agent\\start_api_server.bat")
      (princ)
      (exit)
    )
  )

  ;; 步骤2: 获取用户输入
  (princ "\n")
  (setq query (getstring T "\n请输入桁架设计需求: "))

  (if (or (not query) (= query ""))
    (progn
      (truss-error "未输入设计需求")
      (princ)
      (exit)
    )
  )

  ;; 步骤3: 调用后端API
  (setq response (truss-call-design-api query "nlu"))

  (if (not response)
    (progn
      (truss-error "后端调用失败")
      (princ)
      (exit)
    )
  )

  ;; 步骤4: 解析响应
  (setq status (truss-json-get response "status"))

  (if (= status "success")
    (progn
      (truss-ok "设计完成!")

      ;; 提取设计结果
      (setq geometry (truss-json-get-raw response "geometry"))
      (setq summary (truss-json-get response "summary"))

      ;; 显示摘要
      (if summary
        (progn
          (princ "\n")
          (princ "\n--- 设计摘要 ---")
          (princ (strcat "\n" summary))
        )
      )

      ;; 提示绘制方法
      (princ "\n")
      (princ "\n=========================================================")
      (princ "\n  设计完成!")
      (princ "\n=========================================================")
      (princ "\n")
      (princ "\n由于AutoLISP的JSON解析限制,请使用以下方法查看结果:")
      (princ "\n")
      (princ "\n方法1: 使用Python绘制工具")
      (princ "\n  运行: python truss_design_autocad.py")
      (princ "\n  使用相同的设计需求,结果将自动绘制到CAD")
      (princ "\n")
      (princ "\n方法2: 查看后端日志")
      (princ "\n  后端窗口显示完整的设计参数和分析结果")
      (princ "\n")
      (princ "\n=========================================================")
    )
    (progn
      (setq message (truss-json-get response "message"))
      (truss-error (strcat "设计失败: " message))
    )
  )

  (princ)
)

;;; 检查命令
(defun c:TRUSSCHECK ()
  ;; FIX: Load COM library
  (vl-load-com)

  (princ "\n")
  (princ "\n=========================================================")
  (princ "\n  Backend Connection Check - 后端连接检查")
  (princ "\n=========================================================")
  (princ "\n")
  (princ (strcat "\n后端地址: " *truss-backend-url*))
  (princ "\n")

  (if (truss-check-backend)
    (progn
      (princ "\n")
      (princ "\n[SUCCESS] 后端连接正常,可以使用TRUSSDESIGN命令")
    )
    (progn
      (princ "\n")
      (princ "\n[FAILED] 后端连接失败")
      (princ "\n")
      (princ "\n请检查:")
      (princ "\n  1. 后端服务是否已启动")
      (princ "\n  2. 后端地址是否正确")
      (princ "\n  3. 防火墙是否阻止连接")
    )
  )

  (princ "\n")
  (princ "\n=========================================================")
  (princ)
)

;;; 帮助命令
(defun c:TRUSSHELP ()
  (princ "\n")
  (princ "\n=========================================================")
  (princ "\n  Truss Design Plugin - 帮助")
  (princ "\n=========================================================")
  (princ "\n")
  (princ (strcat "\n插件版本: " *truss-plugin-version*))
  (princ (strcat "\n后端地址: " *truss-backend-url*))
  (princ "\n")
  (princ "\n--- 可用命令 ---")
  (princ "\n")
  (princ "\n  TRUSSDESIGN  - 桁架智能设计")
  (princ "\n                 输入自然语言需求,AI自动设计桁架")
  (princ "\n")
  (princ "\n  TRUSSCHECK   - 检查后端连接")
  (princ "\n                 验证Python后端服务是否运行")
  (princ "\n")
  (princ "\n  TRUSSHELP    - 显示帮助信息")
  (princ "\n                 显示本帮助页面")
  (princ "\n")
  (princ "\n--- 使用示例 ---")
  (princ "\n")
  (princ "\n  Command: TRUSSDESIGN")
  (princ "\n  请输入桁架设计需求: 设计12米跨度桁架")
  (princ "\n")
  (princ "\n--- 需求示例 ---")
  (princ "\n")
  (princ "\n  \"设计一个跨度12米、高度2米的桁架\"")
  (princ "\n  \"24米跨度的厂房桁架,承受3kN/m²荷载\"")
  (princ "\n  \"设计一个20x10米的网架,高度4米\"")
  (princ "\n")
  (princ "\n--- 注意事项 ---")
  (princ "\n")
  (princ "\n  1. 使用前必须先启动Python后端服务")
  (princ "\n     运行: truss_agent\\start_api_server.bat")
  (princ "\n")
  (princ "\n  2. 设计过程需要1-3分钟,请耐心等待")
  (princ "\n")
  (princ "\n  3. 当前版本设计结果显示在后端日志")
  (princ "\n     完整绘制功能请使用Python工具")
  (princ "\n")
  (princ "\n=========================================================")
  (princ)
)


;;;----------------------------------------------------------------------------
;;; 插件初始化
;;;----------------------------------------------------------------------------

(defun truss-init ()
  (princ "\n")
  (princ "\n=========================================================")
  (princ "\n  Truss Design Plugin Loaded")
  (princ "\n  桁架智能设计插件已加载")
  (princ "\n=========================================================")
  (princ "\n")
  (princ (strcat "\n  版本: " *truss-plugin-version*))
  (princ (strcat "\n  后端: " *truss-backend-url*))
  (princ "\n")
  (princ "\n  可用命令:")
  (princ "\n    TRUSSDESIGN  - 开始设计")
  (princ "\n    TRUSSCHECK   - 检查连接")
  (princ "\n    TRUSSHELP    - 显示帮助")
  (princ "\n")
  (princ "\n  输入 TRUSSHELP 查看详细说明")
  (princ "\n")
  (princ "\n=========================================================")
  (princ)
)

;;;============================================================================
;;; V2.0 NEW FEATURES - Auto Drawing Functions
;;;============================================================================

;;;----------------------------------------------------------------------------
;;; 从API响应中提取script_path
;;;----------------------------------------------------------------------------
(defun truss-extract-script-path (json-str / script-path)
  "从JSON响应中提取script_path字段"
  (setq script-path (truss-json-get json-str "script_path"))
  (if script-path
    (progn
      ;; 移除可能的引号
      (if (= (substr script-path 1 1) (chr 34))
        (setq script-path (substr script-path 2 (- (strlen script-path) 2)))
      )
      ;; 转换路径分隔符
      (vl-string-subst "\\" "/" script-path)
    )
    nil
  )
)

;;;----------------------------------------------------------------------------
;;; 执行CAD脚本文件
;;;----------------------------------------------------------------------------
(defun truss-execute-script (script-path / file-exists test-file)
  "执行AutoCAD脚本文件进行绘制"
  (truss-msg (strcat "脚本路径: " script-path))

  ;; FIX: 直接尝试打开文件检查是否存在
  (setq file-exists nil)
  (setq test-file (open script-path "r"))
  (if test-file
    (progn
      (close test-file)
      (setq file-exists T)
    )
  )

  (if file-exists
    (progn
      (truss-ok "正在执行绘图脚本...")
      (truss-msg "请稍等，正在绘制桁架结构...")

      ;; 执行SCRIPT命令
      (command "_.SCRIPT" script-path)

      (truss-ok "绘制完成！")
      T
    )
    (progn
      (truss-error (strcat "脚本文件不存在: " script-path))
      nil
    )
  )
)

;;;----------------------------------------------------------------------------
;;; 自动保存DWG文件
;;;----------------------------------------------------------------------------
(defun truss-auto-save-dwg (script-path / log-dir dwg-name dwg-path timestamp)
  "自动保存绘制的图纸到DWG文件"

  ;; 从script-path提取log目录
  (setq log-dir (vl-filename-directory script-path))

  ;; 生成DWG文件名（使用时间戳）
  (setq timestamp (substr (vl-filename-base (vl-filename-directory script-path)) 12))
  (setq dwg-name (strcat "truss_design_" timestamp ".dwg"))
  (setq dwg-path (strcat log-dir "\\" dwg-name))

  (truss-msg (strcat "正在保存图纸到: " dwg-path))

  ;; 保存到DWG
  (command "_.SAVEAS" "2018" dwg-path "Y")

  ;; 检查文件是否保存成功
  (if (findfile dwg-path)
    (progn
      (truss-ok (strcat "图纸已保存: " dwg-name))
      dwg-path
    )
    (progn
      (truss-error "图纸保存失败")
      nil
    )
  )
)

;;;----------------------------------------------------------------------------
;;; 查找最新的脚本文件
;;;----------------------------------------------------------------------------
(defun truss-find-latest-script (/ dir-list latest-dir script-path)
  "从test_logs目录查找最新的CAD脚本"
  (truss-msg "正在查找最新的设计结果...")

  ;; 获取所有api_design_*目录
  (setq dir-list (vl-directory-files *truss-logs-dir* "api_design_*" -1))

  (if dir-list
    (progn
      ;; 按名称排序，最新的在最后
      (setq dir-list (acad_strlsort dir-list))
      (setq latest-dir (last dir-list))

      ;; 构建脚本路径
      (setq script-path
        (strcat *truss-logs-dir* "\\" latest-dir "\\truss_draw.scr"))

      (truss-ok (strcat "找到最新设计: " latest-dir))
      script-path
    )
    (progn
      (truss-error "未找到任何设计结果")
      nil
    )
  )
)

;;;----------------------------------------------------------------------------
;;; V2.0命令: TRUSSDESIGN2 - 设计+自动绘制
;;;----------------------------------------------------------------------------
(defun c:TRUSSDESIGN2 (/ query response script-path)
  "桁架智能设计v2.0 - 自动绘制版本"
  (vl-load-com)

  (princ "\n=========================================================")
  (princ "\n  Truss Design v2.0 - 桁架智能设计(自动绘制)")
  (princ "\n=========================================================")
  (princ "\n")

  ;; 1. 检查后端连接
  (princ "\n正在检查后端服务...")
  (if (not (truss-check-backend))
    (progn
      (truss-error "后端服务未运行,请先启动后端")
      (princ "\n请运行: start_api_server.bat")
      (princ)
      (exit)
    )
  )
  (truss-ok "后端服务运行正常")
  (princ "\n")

  ;; 2. 获取用户输入
  (setq query (getstring T "\n请输入桁架设计需求: "))

  (if (or (not query) (= query ""))
    (progn
      (truss-error "设计需求不能为空")
      (princ)
      (exit)
    )
  )

  (princ "\n")
  (princ "\n正在调用AI设计后端...")
  (princ "\n这可能需要1-3分钟，请耐心等待...")
  (princ "\n")

  ;; 3. 调用设计API
  (setq response (truss-call-design-api query "nlu"))

  (if response
    (progn
      ;; 4. 检查状态
      (setq status (truss-json-get response "status"))

      (if (= status "success")
        (progn
          (truss-ok "设计完成!")
          (princ "\n")

          ;; 显示摘要
          (setq summary (truss-json-get response "summary"))
          (if summary
            (progn
              (princ "\n--- 设计摘要 ---")
              (princ (strcat "\n" summary))
              (princ "\n")
            )
          )

          ;; 5. 提取脚本路径并绘制
          (setq script-path (truss-extract-script-path response))

          (if script-path
            (progn
              (princ "\n")
              (truss-ok "找到绘图脚本,准备绘制...")
              (princ "\n")

              ;; 执行绘制
              (if (truss-execute-script script-path)
                (progn
                  (princ "\n")

                  ;; Auto save DWG
                  (setq dwg-path (truss-auto-save-dwg script-path))

                  (princ "\n")
                  (princ "\n=========================================================")
                  (princ "\n  设计+绘制+保存完成!")
                  (princ "\n  桁架结构已自动绘制到当前图纸")
                  (if dwg-path
                    (princ (strcat "\n  DWG文件: " dwg-path))
                  )
                  (princ "\n=========================================================")
                )
                (truss-error "绘制失败,请检查脚本文件")
              )
            )
            (progn
              (truss-error "未找到绘图脚本")
              (princ "\n提示: 结果已保存到test_logs目录")
              (princ "\n您可以使用TRUSSDRAW命令单独绘制")
            )
          )
        )
        (progn
          ;; 设计失败
          (setq error-msg (truss-json-get response "error"))
          (truss-error (strcat "设计失败: " (if error-msg error-msg "未知错误")))
        )
      )
    )
    (truss-error "无法连接到后端服务")
  )

  (princ "\n")
  (princ)
)

;;;----------------------------------------------------------------------------
;;; V2.0命令: TRUSSDRAW - 从日志绘制
;;;----------------------------------------------------------------------------
(defun c:TRUSSDRAW (/ script-path dwg-path)
  "从最新的设计日志绘制桁架结构"
  (vl-load-com)

  (princ "\n=========================================================")
  (princ "\n  Truss Draw - 从设计日志绘制桁架")
  (princ "\n=========================================================")
  (princ "\n")

  ;; 查找最新脚本
  (setq script-path (truss-find-latest-script))

  (if script-path
    (progn
      (princ "\n")
      ;; 执行绘制
      (if (truss-execute-script script-path)
        (progn
          (princ "\n")

          ;; Auto save DWG
          (setq dwg-path (truss-auto-save-dwg script-path))

          (princ "\n")
          (princ "\n=========================================================")
          (princ "\n  绘制+保存完成!")
          (if dwg-path
            (princ (strcat "\n  DWG文件: " dwg-path))
          )
          (princ "\n=========================================================")
        )
      )
    )
  )

  (princ "\n")
  (princ)
)

;;;----------------------------------------------------------------------------
;;; V2.0命令: TRUSSCHECK2 - 增强的连接检查
;;;----------------------------------------------------------------------------
(defun c:TRUSSCHECK2 ()
  "后端连接检查 v2.0"
  (vl-load-com)

  (princ "\n=========================================================")
  (princ "\n  Backend Connection Check v2.0 - 后端连接检查")
  (princ "\n=========================================================")
  (princ "\n")
  (princ (strcat "\n后端地址: " *truss-backend-url*))
  (princ (strcat "\n日志目录: " *truss-logs-dir*))
  (princ "\n")

  (princ "\n正在检查后端服务...")

  (if (truss-check-backend)
    (progn
      (truss-ok "后端服务运行正常")
      (princ "\n")

      ;; 检查日志目录
      (if (vl-file-directory-p *truss-logs-dir*)
        (progn
          (truss-ok "日志目录存在")

          ;; 统计设计结果数量
          (setq dir-list (vl-directory-files *truss-logs-dir* "api_design_*" -1))
          (if dir-list
            (truss-ok (strcat "找到 " (itoa (length dir-list)) " 个历史设计结果"))
            (princ "\n[INFO] 暂无历史设计结果")
          )
        )
        (princ "\n[WARNING] 日志目录不存在")
      )

      (princ "\n")
      (princ "\n[SUCCESS] 系统就绪，可以使用TRUSSDESIGN2命令")
    )
    (progn
      (truss-error "后端服务未运行")
      (princ "\n")
      (princ "\n请先启动后端服务:")
      (princ "\n  cd truss_agent")
      (princ "\n  start_api_server.bat")
    )
  )

  (princ "\n")
  (princ "\n=========================================================")
  (princ)
)

;;;----------------------------------------------------------------------------
;;; V2.0命令: TRUSSHELP2 - v2.0帮助
;;;----------------------------------------------------------------------------
(defun c:TRUSSHELP2 ()
  "显示v2.0插件帮助信息"
  (princ "\n")
  (princ "\n=========================================================")
  (princ "\n  Truss Design Plugin v2.0 - 帮助")
  (princ "\n  桁架智能设计插件 v2.0")
  (princ "\n=========================================================")
  (princ "\n")
  (princ (strcat "\n  版本: " *truss-plugin-version*))
  (princ (strcat "\n  后端: " *truss-backend-url*))
  (princ "\n")
  (princ "\n  新增功能(v2.0):")
  (princ "\n    - 自动绘制桁架到CAD图纸")
  (princ "\n    - 自动保存DWG文件")
  (princ "\n    - 从历史设计日志绘制")
  (princ "\n    - 增强的系统检查")
  (princ "\n")
  (princ "\n  可用命令:")
  (princ "\n    TRUSSDESIGN2 - 设计+绘制+保存")
  (princ "\n    TRUSSDRAW    - 从日志绘制+保存")
  (princ "\n    TRUSSCHECK2  - 增强的连接检查")
  (princ "\n    TRUSSHELP2   - 显示此帮助")
  (princ "\n")
  (princ "\n  使用示例:")
  (princ "\n    Command: TRUSSDESIGN2")
  (princ "\n    请输入桁架设计需求: 设计12米跨度桁架")
  (princ "\n    [等待1-2分钟...]")
  (princ "\n    [自动绘制+保存完成!]")
  (princ "\n    DWG保存在: test_logs/api_design_xxx/")
  (princ "\n")
  (princ "\n  注意事项:")
  (princ "\n    - 必须先启动后端服务(start_api_server.bat)")
  (princ "\n    - 设计通常需要1-3分钟")
  (princ "\n    - DWG自动保存到test_logs目录")
  (princ "\n    - 无需手动保存图纸")
  (princ "\n")
  (princ "\n=========================================================")
  (princ)
)

;; 自动执行初始化（暂时注释，避免加载错误）
;; (truss-init)

;; v2.0.2启动消息（简化版）
(princ "\n")
(princ "\n=========================================================")
(princ "\n  Truss Design Plugin v2.0.2 Loaded")
(princ "\n  桁架智能设计插件 v2.0.2 已加载")
(princ "\n=========================================================")
(princ "\n")
(princ "\n可用命令:")
(princ "\n  TRUSSDESIGN, TRUSSCHECK, TRUSSHELP")
(princ "\n  TRUSSDESIGN2, TRUSSDRAW, TRUSSCHECK2, TRUSSHELP2")
(princ "\n")
(princ "\n输入 TRUSSHELP 或 TRUSSHELP2 查看详细说明")
(princ "\n")
(princ "\n=========================================================")
(princ "\n")

;;;============================================================================
;;; End of truss_design_v2.lsp
;;;============================================================================
