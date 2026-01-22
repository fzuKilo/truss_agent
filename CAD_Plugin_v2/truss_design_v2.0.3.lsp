;;;============================================================================
;;; Truss Design Plugin for AutoCAD - Simplified Working Version v2.0.3
;;;============================================================================

;; Global configuration
(setq *truss-backend-url* "http://127.0.0.1:8000")
(setq *truss-timeout* 300)
(setq *truss-plugin-version* "2.0.3-simplified")
(setq *truss-debug* nil)

;;;----------------------------------------------------------------------------
;;; Utility Functions
;;;----------------------------------------------------------------------------

(defun truss-msg (msg)
  (princ (strcat "\n" msg))
  (princ)
)

(defun truss-error (msg)
  (princ (strcat "\n[ERROR] " msg))
  (princ)
)

(defun truss-ok (msg)
  (princ (strcat "\n[OK] " msg))
  (princ)
)

;;;----------------------------------------------------------------------------
;;; HTTP Communication
;;;----------------------------------------------------------------------------

(defun truss-create-http (/ http-obj)
  (vl-load-com)
  (setq http-obj (vlax-create-object "WinHttp.WinHttpRequest.5.1"))
  http-obj
)

(defun truss-http-get (url / http result)
  (setq http (truss-create-http))
  (if http
    (progn
      (vlax-invoke-method http 'Open "GET" url :vlax-false)
      (vlax-invoke-method http 'SetTimeouts 5000 5000 60000 60000)
      (vlax-invoke-method http 'Send)
      (setq result (vlax-get-property http 'ResponseText))
      (vlax-release-object http)
      result
    )
    nil
  )
)

(defun truss-http-post (url json-data / http result)
  (setq http (truss-create-http))
  (if http
    (progn
      (vlax-invoke-method http 'Open "POST" url :vlax-false)
      (vlax-invoke-method http 'SetRequestHeader "Content-Type" "application/json")
      (vlax-invoke-method http 'SetTimeouts 5000 5000 300000 300000)
      (vlax-invoke-method http 'Send json-data)
      (setq result (vlax-get-property http 'ResponseText))
      (vlax-release-object http)
      result
    )
    nil
  )
)

;;;----------------------------------------------------------------------------
;;; Backend Communication
;;;----------------------------------------------------------------------------

(defun truss-check-backend (/ url response)
  (setq url (strcat *truss-backend-url* "/health"))
  (setq response (truss-http-get url))
  (if response
    T
    nil
  )
)

(defun truss-call-design-api (query mode / url json-data response)
  (setq url (strcat *truss-backend-url* "/api/design/run"))
  (setq json-data
    (strcat "{" (chr 34) "query" (chr 34) ":" (chr 34) query (chr 34) ","
            (chr 34) "mode" (chr 34) ":" (chr 34) mode (chr 34) "}")
  )
  (setq response (truss-http-post url json-data))
  response
)

;;;----------------------------------------------------------------------------
;;; Main Commands
;;;----------------------------------------------------------------------------

(defun c:TRUSSCHECK ()
  (vl-load-com)
  (princ "\n")
  (princ "\n=========================================================")
  (princ "\n  Backend Connection Check")
  (princ "\n=========================================================")
  (princ "\n")
  (princ (strcat "\nBackend URL: " *truss-backend-url*))
  (princ "\n")
  (truss-msg "Checking backend service...")

  (if (truss-check-backend)
    (progn
      (truss-ok "Backend service is running")
      (princ "\n[SUCCESS] You can use TRUSSDESIGN command")
    )
    (progn
      (truss-error "Backend service is not running")
      (princ "\nPlease start: start_api_server.bat")
    )
  )
  (princ "\n=========================================================")
  (princ)
)

(defun c:TRUSSDESIGN (/ query response)
  (vl-load-com)
  (princ "\n")
  (princ "\n=========================================================")
  (princ "\n  Truss Design - Intelligent Design System")
  (princ "\n=========================================================")

  ;; Check backend
  (if (not (truss-check-backend))
    (progn
      (truss-error "Backend service is not running")
      (princ)
      (exit)
    )
  )

  ;; Get user input
  (setq query (getstring T "\nPlease enter design requirement: "))

  (if (or (not query) (= query ""))
    (progn
      (truss-error "No design requirement entered")
      (princ)
      (exit)
    )
  )

  ;; Call API
  (truss-msg "Calling AI design backend...")
  (truss-msg "This may take 1-3 minutes, please wait...")

  (setq response (truss-call-design-api query "nlu"))

  (if response
    (progn
      (truss-ok "Design completed!")
      (princ "\n")
      (princ "\nResults saved to backend log directory")
      (princ "\nUse Python tool to view full results")
    )
    (truss-error "Backend call failed")
  )

  (princ "\n=========================================================")
  (princ)
)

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
  (princ "\n  TRUSSCHECK   - 检查后端连接")
  (princ "\n  TRUSSDESIGN  - 桁架智能设计")
  (princ "\n  TRUSSHELP    - 显示帮助信息")
  (princ "\n")
  (princ "\n--- 使用示例 ---")
  (princ "\n")
  (princ "\n  Command: TRUSSDESIGN")
  (princ "\n  请输入桁架设计需求: 设计12米跨度桁架")
  (princ "\n")
  (princ "\n=========================================================")
  (princ)
)

;;;----------------------------------------------------------------------------
;;; Initialization
;;;----------------------------------------------------------------------------

(princ "\n")
(princ "\n=========================================================")
(princ "\n  Truss Design Plugin v2.0.3 Loaded")
(princ "\n  桁架智能设计插件 v2.0.3 已加载")
(princ "\n=========================================================")
(princ "\n")
(princ "\n  可用命令:")
(princ "\n    TRUSSCHECK   - 检查连接")
(princ "\n    TRUSSDESIGN  - 开始设计")
(princ "\n    TRUSSHELP    - 显示帮助")
(princ "\n")
(princ "\n  输入 TRUSSHELP 查看详细说明")
(princ "\n")
(princ "\n=========================================================")
(princ)

;;;============================================================================
;;; End of truss_design_v2.0.3.lsp
;;;============================================================================
