local function marker(index, unit, group, kind, opening)
  local content = string.format(
    '#metadata((block: %d, unit: %d, group: %d, kind: "%s", opening: %d))<seminar-pagination-anchor>',
    index, unit, group, kind, opening or 0
  )
  -- A trailing invisible node can attach to the next block. A zero-size
  -- inline box keeps the end marker on the line it describes.
  if kind == "end" then return "#box(width: 0pt, height: 0pt)[" .. content .. "]" end
  return "#[" .. content .. "]"
end

local function trailing_break(inline)
  return inline.t == "Space" or inline.t == "SoftBreak" or inline.t == "LineBreak"
    or (inline.t == "RawInline" and inline.format == "html"
      and inline.text:lower():match("^<br%s*/?%s*>$") ~= nil)
end

local function mark_block(block, index)
  local unit, group = 0, 0
  local function mark_text(inlines, row_group)
    local last = #inlines
    while last > 0 and trailing_break(inlines[last]) do last = last - 1 end
    if last == 0 then return end
    unit = unit + 1
    if row_group == nil then group = group + 1 end
    local current_group = row_group or group
    inlines:insert(last + 1, pandoc.RawInline("typst", marker(index, unit, current_group, "end")))
    inlines:insert(1, pandoc.RawInline("typst", marker(index, unit, current_group, "start")))
  end
  local function mark_text_blocks(blocks, row_group)
    local function textual(item)
      mark_text(item.content, row_group)
      return item, false
    end
    return blocks:walk({traverse = "topdown", Plain = textual, Para = textual})
  end
  local function textual(item)
    mark_text(item.content)
    return item, false
  end
  local function mark_table(tbl)
    tbl.caption.long = mark_text_blocks(tbl.caption.long)
    local function mark_rows(rows)
      for _, row in ipairs(rows) do
        group = group + 1
        local row_group = group
        for _, cell in ipairs(row.cells) do
          cell.contents = mark_text_blocks(cell.contents, row_group)
        end
      end
    end
    mark_rows(tbl.head.rows)
    for _, body in ipairs(tbl.bodies) do
      mark_rows(body.head)
      mark_rows(body.body)
    end
    mark_rows(tbl.foot.rows)
    return tbl, false
  end
  local function mark_code(code)
    unit = unit + 1
    group = group + 1
    local before = string.format([[
#[
#show raw.line: it => {
  if it.number == 1 [%s]
  it
  if it.number == it.count [%s]
}
]], marker(index, unit, group, "start"), marker(index, unit, group, "end"))
    return {pandoc.RawBlock("typst", before), code, pandoc.RawBlock("typst", "]")}, false
  end

  -- A Blocks walk also visits the root block. Only inspect Pandoc's
  -- structured content: arbitrary raw markup may manage its own page flow.
  local blocks = pandoc.Blocks({block}):walk({
    traverse = "topdown",
    Plain = textual,
    Para = textual,
    Header = textual,
    Table = mark_table,
    CodeBlock = mark_code,
    LineBlock = function(lines)
      for _, line in ipairs(lines.content) do mark_text(line) end
      return lines, false
    end,
  })
  return blocks, unit > 0
end

local function table_leads(blocks, index)
  local last = index - 1
  local preceding = blocks[last]
  if preceding and preceding.t == "RawBlock" and preceding.format == "typst" then
    local raw = preceding.text:match("^%s*(.-)%s*$")
    if raw == "#pagebreak()" or raw == "#pagebreak(weak: true)" then last = last - 1 end
  end

  local first, chars, heading = last + 1, 0, nil
  for i = last, math.max(1, last - 4), -1 do
    local block = blocks[i]
    if block.t == "Header" then
      heading = i
    elseif block.t == "Para" then
      chars = chars + utf8.len(pandoc.utils.stringify(block))
      if chars > 600 then break end
    else
      break
    end
    first = i
  end

  local leads = {}
  for i = heading or first, last do leads[#leads + 1] = i end
  return leads
end

function Pandoc(doc)
  local enabled = doc.meta["seminar-pagination"]
  if FORMAT ~= "typst" or (enabled ~= nil and pandoc.utils.stringify(enabled) == "false") then
    return doc
  end
  doc.meta["seminar-pagination-active"] = true
  doc.meta["seminar-pagination-thorough"] = enabled ~= nil and pandoc.utils.stringify(enabled) == "thorough"

  local marked, tracked, openings, claimed = {}, {}, {}, {}
  local leads, delimited = {}, {}
  for index, block in ipairs(doc.blocks) do
    if block.t == "Table" then
      local preceding = table_leads(doc.blocks, index)
      if #preceding > 0 then
        leads[index], delimited[index] = preceding, true
        for _, lead in ipairs(preceding) do delimited[lead] = true end
      end
    end
  end
  for index, block in ipairs(doc.blocks) do
    if block.t == "Header" then
      block.content:insert(1, pandoc.RawInline("typst", marker(index, 0, 0, "heading")))
      marked[index] = {block}
    else
      marked[index], tracked[index] = mark_block(block, index)
    end
  end
  for index, block in ipairs(doc.blocks) do
    if block.t == "Header" then
      local next_index = index + 1
      local following = doc.blocks[next_index]
      while following and following.t == "Header" and following.level > block.level do
        next_index = next_index + 1
        following = doc.blocks[next_index]
      end
      if tracked[next_index] and not claimed[next_index] then
        openings[index], claimed[next_index] = next_index, true
      end
    elseif tracked[index] and not claimed[index] then
      openings[index] = index
    end
  end

  local blocks = pandoc.Blocks({})
  for index, contents in ipairs(marked) do
    if doc.blocks[index].t == "Table" then
      blocks:insert(pandoc.RawBlock("typst", marker(index, 0, 0, "table")))
    end
    local opening = openings[index]
    if opening then
      blocks:insert(pandoc.RawBlock("typst", string.format(
        '%s\n#if sys.inputs.at("seminar-breaks", default: "").split(",").contains("%d") { pagebreak(weak: true) }',
        marker(index, 0, 0, "candidate", opening), index
      )))
    end
    if leads[index] then
      for _, lead in ipairs(leads[index]) do
        blocks:insert(pandoc.RawBlock("typst", marker(index, 0, 0, "table-lead", lead)))
      end
    end
    if delimited[index] then
      blocks:insert(pandoc.RawBlock("typst", string.format("// seminar-begin %d", index)))
    end
    blocks:extend(contents)
    if delimited[index] then
      blocks:insert(pandoc.RawBlock("typst", string.format("// seminar-end %d", index)))
    end
  end
  doc.blocks = blocks
  return doc
end
