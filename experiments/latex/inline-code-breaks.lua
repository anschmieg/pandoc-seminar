local function conditional_breaks(code)
  if code.identifier ~= "" or #code.classes > 0 or #code.attributes > 0 then return end

  local parts = pandoc.Inlines({})
  local start = 1
  for after in code.text:gmatch("[,(] *()") do
    if after <= #code.text then
      parts:insert(pandoc.Code(code.text:sub(start, after - 1)))
      parts:insert(pandoc.RawInline("latex", "\\allowbreak{}"))
      start = after
    end
  end
  if start == 1 then return end
  parts:insert(pandoc.Code(code.text:sub(start)))
  return parts
end

local function skip(element)
  return element, false
end

local function prose(block)
  block.content = block.content:walk({
    traverse = "topdown",
    Code = conditional_breaks,
    Image = skip,
    Link = skip,
    Note = skip,
  })
  return block, false
end

function Pandoc(doc)
  -- Keep code in captions, headings and cells on Pandoc's ordinary path.
  doc.blocks = doc.blocks:walk({
    traverse = "topdown",
    Figure = skip,
    Table = skip,
    Para = prose,
    Plain = prose,
  })
  return doc
end
