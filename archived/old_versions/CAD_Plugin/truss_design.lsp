;;;============================================================================
;;; Truss Design Plugin for AutoCAD
;;; 桁架智能设计插件 - AutoLISP版本
;;;
;;; 版本: 1.0
;;; 日期: 2025-11-20
;;; 说明: 通过AutoCAD命令行直接调用AI桁架设计系统
;;;============================================================================

;;;----------------------------------------------------------------------------
;;; 全局配置
;;;----------------------------------------------------------------------------

;; 后端服务器地址
(setq *truss-backend-url* "http://127.0.0.1:8000")

;; 超时设置(秒)
(setq *truss-timeout* 300)

;; 插件版本
(setq *truss-plugin-version* "1.0")

;; 调试模式
(setq *truss-debug* nil)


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
(defun truss-create-http ()
  (vl-load-com)
  (setq http-obj (vlax-create-object "WinHttp.WinHttpRequest.5.1"))
  http-obj
)

;;; 发送GET请求
(defun truss-http-get (url / http result)
  (setq http (truss-create-http))
  (if http
    (progn
      (truss-debug (strcat "GET: " url))
      (vl-catch-all-apply
        '(lambda ()
          (vlax-invoke-method http 'Open "GET" url :vlax-false)
          (vlax-invoke-method http 'SetTimeouts 5000 5000 (* *truss-timeout* 1000) (* *truss-timeout* 1000))
          (vlax-invoke-method http 'Send)
          (setq result (vlax-get-property http 'ResponseText))
        )
      )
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
      (vl-catch-all-apply
        '(lambda ()
          (vlax-invoke-method http 'Open "POST" url :vlax-false)
          (vlax-invoke-method http 'SetRequestHeader "Content-Type" "application/json")
          (vlax-invoke-method http 'SetTimeouts 5000 5000 (* *truss-timeout* 1000) (* *truss-timeout* 1000))
          (vlax-invoke-method http 'Send json-data)
          (setq result (vlax-get-property http 'ResponseText))
        )
      )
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
            ((= first-char "\"")
             (setq start-pos (+ start-pos 1))
             (setq end-pos (vl-string-search "\"" json-str start-pos))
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
                        (not (member (substr json-str (+ end-pos 2) 1) '("," "}" "]" " " "\n"))))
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

;; 自动执行初始化
(truss-init)

;;;============================================================================
;;; End of truss_design.lsp
;;;============================================================================
