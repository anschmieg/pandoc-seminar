-- Run after citeproc. Appendix is an explicit top-level Div with class appendix.
function Pandoc(doc)
 local meta=doc.meta
 local function enabled(key)
  local v=meta[key]
  if v==nil then return false end
  if type(v)~='boolean' then error(key..' must be YAML true or false') end
  return v
 end
 if meta['cover-layout']~=nil then error('cover-layout is obsolete: use cover: false, true or shared') end
 local cover = meta.cover
 if cover ~= nil and type(cover) ~= 'boolean' and pandoc.utils.stringify(cover) ~= 'shared' then
  error('cover must be false, true or shared')
 end
 if cover and (not meta.title or pandoc.utils.stringify(meta.title):match('^%s*$')) then error('cover requires title') end
 local tables,figures=enabled('list-of-tables'),enabled('list-of-figures')
 local placement=meta['list-placement'] and pandoc.utils.stringify(meta['list-placement']) or 'back'
 if placement~='front' and placement~='back' then error('list-placement must be front or back') end
 if not tables and not figures then return doc end
 local source=''
 if tables then source=source..'#heading(level: 1, outlined: false, numbering: none)[List of Tables]\n#outline(title: none, target: figure.where(kind: table))\n' end
 if figures then source=source..'#heading(level: 1, outlined: false, numbering: none)[List of Figures]\n#outline(title: none, target: figure.where(kind: image))\n' end
 local inserts=pandoc.RawBlock('typst',source)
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
