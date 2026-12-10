-- office-tables.lua
-- Pandoc 3.x -> Typst: semantic, repeatable table headers and proportional columns.
-- Designed for regular Markdown tables. Complex Pandoc tables are left unchanged.
-- No external Lua modules required.

if FORMAT ~= "typst" then
  return {}
end

local function trimmed(s)
  return (s:gsub("^%s+", ""):gsub("%s+$", ""))
end

local function plain(cell)
  return trimmed(pandoc.utils.stringify(cell.contents))
end

local function chars(s)
  local ok, n = pcall(utf8.len, s)
  return ok and n or #s
end

local function is_code(s)
  s = trimmed(s)
  -- Scores, grades, short numbers, and symbols should use narrow columns.
  return chars(s) <= 5 and s:match("^[%+%-0-9Uu%.%?,/ ]+$") ~= nil
end

local function is_date(s)
  return s:match("^%d%d?([./%-])%d%d?%1%d%d%d%d$") ~= nil
    or s:match("^%d%d%d%d%-%d%d?%-%d%d?$") ~= nil
end

local function collect_rows(t)
  local headers, data, footer = {}, {}, {}
  for _, row in ipairs(t.head.rows) do headers[#headers + 1] = row end
  for _, section in ipairs(t.bodies) do
    -- Nontrivial body headers and row-header columns need special treatment.
    if #section.head > 0 or section.row_head_columns > 0 then return nil end
    for _, row in ipairs(section.body) do data[#data + 1] = row end
  end
  for _, row in ipairs(t.foot.rows) do footer[#footer + 1] = row end
  return headers, data, footer
end

local function is_simple(rows, n)
  for _, row in ipairs(rows) do
    if #row.cells ~= n then return false end
    for _, cell in ipairs(row.cells) do
      if cell.row_span ~= 1 or cell.col_span ~= 1 then return false end
    end
  end
  return true
end

local function typst_string(value)
  return '"' .. value:gsub('\\', '\\\\'):gsub('"', '\\"') .. '"'
end

local function column_profiles(headers, data, footer, n)
  local profiles, centered, date_columns = {}, {}, {}
  for col = 1, n do
    local count, volume, scores, dates, peak = 0, 0, 0, 0, 0
    local seen, words = {}, {}
    local function collect(row, is_body)
      local text = plain(row.cells[col])
      if text == "" then return end
      local length = chars(text)
      if is_body then
        count = count + 1
        if is_code(text) then scores = scores + 1 end
        if is_date(text) then dates = dates + 1 end
      end
      volume = volume + length
      peak = math.max(peak, length)
      for word in text:gmatch("%S+") do
        if not seen[word] then
          seen[word] = true
          words[#words + 1] = {value = word, length = chars(word)}
        end
      end
    end
    for _, row in ipairs(headers) do collect(row, false) end
    for _, row in ipairs(data) do collect(row, true) end
    for _, row in ipairs(footer) do collect(row, false) end
    table.sort(words, function(a, b)
      if a.length == b.length then return a.value < b.value end
      return a.length > b.length
    end)
    local samples = {}
    for i = 1, math.min(8, #words) do samples[i] = typst_string(words[i].value) end
    local word_list = table.concat(samples, ", ") .. (#samples == 1 and "," or "")
    local score_col = count > 0 and scores / count >= 0.85 and words[1].length <= 12
    local date_col = count > 0 and dates == count
    profiles[col] = string.format(
      "(words: (%s), volume: %d, peak: %d, compact: %s)", word_list, volume, peak, tostring(score_col or date_col)
    )
    centered[col] = score_col
    date_columns[col] = date_col
  end
  return profiles, centered, date_columns
end

local function write_markup(blocks)
  -- A Typst markup backslash needs trailing whitespace. An explicit call
  -- preserves the break even immediately before a closing content bracket.
  local function linebreak()
    return pandoc.RawInline("typst", "#linebreak()")
  end
  local doc = pandoc.Pandoc(blocks):walk({
    LineBreak = linebreak,
    RawInline = function(inline)
      if inline.format == "html" and inline.text:lower():match("^<br%s*/?%s*>$") then
        return linebreak()
      end
    end,
  })
  return trimmed(pandoc.write(doc, "typst"))
end

local function cell_typst(cell, center, header, date_col)
  local content = write_markup(cell.contents)
  if header then
    content = "#strong[" .. content .. "]"
  elseif date_col and is_date(plain(cell)) then
    content = "#box[" .. content .. "]"
  end
  local align = center and "center + top" or "left + top"
  return "table.cell(" .. (header and "fill: academic-theme, " or "") .. "align: " .. align .. ")[" .. content .. "]"
end

local function row_typst(row, centered, date_columns, header)
  local cells = {}
  for col, cell in ipairs(row.cells) do
    cells[#cells + 1] = "    " .. cell_typst(cell, centered[col], header, date_columns[col])
  end
  return table.concat(cells, ",\n")
end

local function caption_typst(caption)
  if not caption or not caption.long or #caption.long == 0 then return nil end
  return write_markup(caption.long)
end

local function render_table(t, preserve_widths, allow_landscape, layout_id)
  local n = #t.colspecs
  if n == 0 then return nil end
  -- Pandoc also fills colspecs from pipe-table separator lengths; opt in
  -- only when the document author intends to honor those input widths.
  local explicit = {}
  local explicit_count = 0
  for i, spec in ipairs(t.colspecs) do
    if spec[2] and spec[2] > 0 then explicit[i] = string.format("%.4f%%", spec[2] * 100); explicit_count = explicit_count + 1 end
  end
  if preserve_widths and explicit_count > 0 and explicit_count < n then return nil end
  local headers, data, footer = collect_rows(t)
  if not headers then return nil end

  local all = {}
  for _, rows in ipairs({headers, data, footer}) do
    for _, row in ipairs(rows) do all[#all + 1] = row end
  end
  if not is_simple(all, n) then return nil end

  local profiles, centered, date_columns = column_profiles(headers, data, footer, n)
  local items = {}
  if #headers > 0 then
    local head_rows = {}
    for _, row in ipairs(headers) do
      head_rows[#head_rows + 1] = row_typst(row, centered, date_columns, true)
    end
    items[#items + 1] = "  table.header(\n" .. table.concat(head_rows, ",\n") .. "\n  )"
  end
  for _, row in ipairs(data) do items[#items + 1] = row_typst(row, centered, date_columns) end
  if #footer > 0 then
    local foot_rows = {}
    for _, row in ipairs(footer) do foot_rows[#foot_rows + 1] = row_typst(row, centered, date_columns) end
    items[#items + 1] = "  table.footer(\n" .. table.concat(foot_rows, ",\n") .. "\n  )"
  end

  local expression
  if preserve_widths and explicit_count == n then
    expression = "table(\n  columns: (" .. table.concat(explicit, ", ") .. ",),\n"
  else
    expression = "academic-fit-table(\n  " .. layout_id .. ", (" .. table.concat(profiles, ", ") .. ",),\n"
  end
  expression = expression .. table.concat(items, ",\n") .. "\n)"
  local caption = caption_typst(t.caption)
  local output
  if caption then
    output = "#figure(\n" .. expression .. ",\nkind: table,\ncaption: [" .. caption .. "],\n)"
  else
    output = "#" .. expression
  end

  local id = t.attr and t.attr.identifier or ""
  if id and id ~= "" then
    output = output .. " <" .. id .. ">"
  end
  -- Keep genuinely short tables together; long tables must remain breakable.
  local total = 0
  for _, row in ipairs(all) do for _, cell in ipairs(row.cells) do total = total + chars(plain(cell)) end end
  if #all <= 4 and total <= 400 then
    output = "#block(breakable: false)[\n" .. output .. "\n]"
  elseif allow_landscape and n >= 4 then
    output = "#academic-landscape-table(" .. layout_id .. ")[\n" .. output .. "\n]"
  end
  return pandoc.RawBlock("typst", output)
end

function Pandoc(doc)
  local layout_id = 0
  local function render(t, preserve_widths, allow_landscape)
    layout_id = layout_id + 1
    return render_table(t, preserve_widths, allow_landscape, layout_id)
  end
  local preserve_widths = doc.meta["table-preserve-input-widths"] == true
  local landscape = doc.meta["table-landscape"]
  if landscape ~= nil and type(landscape) ~= "boolean" and pandoc.utils.stringify(landscape) ~= "auto" then
    error("table-landscape must be auto, true, or false")
  end
  if landscape ~= false then
    -- Dedicated pages must be emitted at document level, outside cover content,
    -- lists and other containers that cannot contain page breaks.
    for index, block in ipairs(doc.blocks) do
      if block.t == "Table" then
        doc.blocks[index] = render(block, preserve_widths, true) or block
      end
    end
  end
  return doc:walk({
    Table = function(t) return render(t, preserve_widths, false) end,
  })
end
