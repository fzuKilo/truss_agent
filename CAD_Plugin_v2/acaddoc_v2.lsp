;;;============================================================================
;;; acaddoc_v2.lsp - AutoCAD自动加载配置 (v2.0)
;;;
;;; 说明: 将此文件放在AutoCAD支持文件搜索路径中
;;;       或与truss_design_v2.lsp放在同一目录
;;;       AutoCAD会在每次打开图纸时自动加载v2.0插件
;;;============================================================================

;; 获取当前LSP文件的目录
(setq *truss-plugin-v2-dir*
  (vl-filename-directory (findfile "acaddoc_v2.lsp")))

;; 自动加载truss_design_v2.lsp
(if *truss-plugin-v2-dir*
  (progn
    (setq truss-lsp-v2-path
      (strcat *truss-plugin-v2-dir* "\\truss_design_v2.lsp"))

    (if (findfile truss-lsp-v2-path)
      (progn
        (load truss-lsp-v2-path)
        (princ "\n[AutoLoad] Truss Design Plugin v2.0 已自动加载")
      )
      (princ "\n[Warning] 未找到 truss_design_v2.lsp")
    )
  )
  (princ "\n[Warning] 无法确定v2.0插件目录")
)

(princ)

;;;============================================================================
;;; End of acaddoc_v2.lsp
;;;============================================================================
