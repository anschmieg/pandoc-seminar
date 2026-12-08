local function anchor(block, row, kind, opening)
  return pandoc.RawInline("typst", string.format(
    '#[#metadata((block: %d, row: %d, kind: "%s", opening: %d))<seminar-pagination-anchor>]',
    block, row, kind, opening or 0
  ))
end

local function mark_rows(rows, index, row_number)
  for _, row in ipairs(rows) do
    row_number = row_number + 1
    -- Anchor the first textual cell, including headers repeated by Typst.
    for _, cell in ipairs(row.cells) do
      local first = cell.contents[1]
      if first and (first.t == "Plain" or first.t == "Para") and #first.content > 0 then
        first.content:insert(1, anchor(index, row_number, "row"))
        break
      end
    end
  end
  return row_number
end

function Pandoc(doc)
  if FORMAT ~= "typst" or doc.meta["seminar-pagination"] ~= true then
    return doc
  end

  local blocks = pandoc.Blocks({})
  for index, block in ipairs(doc.blocks) do
    if block.t == "Header" then
      local opening = 0
      if block.level == 1 then
        local next_index = index + 1
        local following = doc.blocks[next_index]
        while following and following.t == "Header" and following.level > block.level do
          next_index = next_index + 1
          following = doc.blocks[next_index]
        end
        if following and following.t == "Para" then
          opening = next_index
          blocks:insert(pandoc.RawBlock("typst", string.format(
            '#if sys.inputs.at("seminar-breaks", default: "").split(",").contains("%d") { pagebreak(weak: true) }',
            index
          )))
        end
      end
      block.content:insert(1, anchor(index, 0, "heading", opening))
    elseif block.t == "Para" then
      block.content:insert(1, anchor(index, 0, "start"))
      block.content:insert(anchor(index, 0, "end"))
    elseif block.t == "Table" then
      local row = mark_rows(block.head.rows, index, 0)
      for _, body in ipairs(block.bodies) do
        row = mark_rows(body.head, index, row)
        row = mark_rows(body.body, index, row)
      end
      mark_rows(block.foot.rows, index, row)
    end
    blocks:insert(block)
  end
  doc.blocks = blocks
  return doc
end
