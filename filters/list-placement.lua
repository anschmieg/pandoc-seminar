-- Run after citeproc. Appendix is an explicit top-level Div with class appendix.
function Pandoc(doc)
 local meta=doc.meta
 local function enabled(key)
  local v=meta[key]
  if v==nil then return false end
  if type(v)~='boolean' then error(key..' must be YAML true or false') end
  return v
 end
 local tables,figures=enabled('list-of-tables'),enabled('list-of-figures')
 local placement=meta['list-placement'] and pandoc.utils.stringify(meta['list-placement']) or 'back'
 if placement~='front' and placement~='back' then error('list-placement must be front or back') end
 local seminar_latex=FORMAT:match('[^/\\\\]+$')=='seminar-latex.lua'
 local latex_writer=FORMAT=='latex' or seminar_latex
 local format=latex_writer and 'latex' or 'typst'
 if format=='latex' then
  -- The native Pandoc template already renders explicitly enabled lot/lof.
  local variables=PANDOC_WRITER_OPTIONS.variables
  local function native_list(key)
   if variables[key] then return tostring(variables[key])~='' end
   return meta[key] and pandoc.utils.stringify(meta[key])~=''
  end
  tables=tables and not native_list('lot')
  figures=figures and not native_list('lof')
 end
 if not tables and not figures then return doc end
 local source=''
 if format=='latex' then
  if seminar_latex and figures and placement=='back' then source='\\FloatBarrier\n' end
  if tables then source=source..'\\listoftables\n' end
  if figures then source=source..'\\listoffigures\n' end
 else
  if tables then source=source..'#heading(level: 1, outlined: false, numbering: none)[List of Tables]\n#outline(title: none, target: figure.where(kind: table))\n' end
  if figures then source=source..'#heading(level: 1, outlined: false, numbering: none)[List of Figures]\n#outline(title: none, target: figure.where(kind: image))\n' end
 end
 local inserts=pandoc.RawBlock(format,source)
 if placement=='front' then doc.blocks:insert(1,inserts);return doc end
 local index=nil; local refs=nil
 for i,block in ipairs(doc.blocks) do
  if block.t=='Div' and block.identifier=='refs' then if refs then error('duplicate bibliography div') end; refs=i end
  if block.t=='Div' and block.classes:includes('appendix') then
   if index then error('only one top-level appendix section allowed') end
   index=i
  end
 end
 if index then
  if not refs or refs>=index then error('back lists before appendix require a bibliography div {#refs} before appendix') end
  doc.blocks:insert(index,inserts)
 else doc.blocks:insert(inserts) end
 return doc
end
