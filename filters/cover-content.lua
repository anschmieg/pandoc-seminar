function Pandoc(doc)
  local cover = doc.meta.cover
  if doc.meta['cover-layout'] ~= nil then
    error('cover-layout is obsolete: use cover: false, true or shared')
  end
  if cover ~= nil and type(cover) ~= 'boolean' and pandoc.utils.stringify(cover) ~= 'shared' then
    error('cover must be false, true or shared')
  end
  if not cover then
    return doc
  end
  if not doc.meta.title or pandoc.utils.stringify(doc.meta.title):match('^%s*$') then
    error('cover requires title')
  end

  local cover_index
  for index, block in ipairs(doc.blocks) do
    if block.t == 'Div' and block.classes:includes('cover-content') then
      if cover_index or doc.meta['cover-content'] ~= nil then
        error('use a single cover-content field or fenced Div')
      end
      cover_index = index
    end
  end
  if cover_index then
    local block = doc.blocks:remove(cover_index)
    doc.meta['cover-content'] = pandoc.MetaBlocks(block.content)
  end
  return doc
end
