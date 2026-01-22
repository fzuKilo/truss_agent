;;;============================================================================
;;; acaddoc.lsp - AutoCAD自动加载配置
;;;
;;; 说明: 将此文件放在AutoCAD支持文件搜索路径中
;;;       或与truss_design.lsp放在同一目录
;;;       AutoCAD会在每次打开图纸时自动加载插件
;;;============================================================================

;; 获取当前LSP文件的目录
(setq *truss-plugin-dir*
  (vl-filename-directory (findfile "acaddoc.lsp")))

;; 自动加载truss_design.lsp
(if *truss-plugin-dir*
  (progn
    (setq truss-lsp-path
      (strcat *truss-plugin-dir* "\\truss_design.lsp"))

    (if (findfile truss-lsp-path)
      (progn
        (load truss-lsp-path)
        (princ "\n[AutoLoad] Truss Design Plugin 已自动加载")
      )
      (princ "\n[Warning] 未找到 truss_design.lsp")
    )
  )
  (princ "\n[Warning] 无法确定插件目录")
)

(princ)

;;;============================================================================
;;; End of acaddoc.lsp
;;;============================================================================
