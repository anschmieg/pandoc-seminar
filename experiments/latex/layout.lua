-- Optional layout profiles, keyed by top-level table ordinal.
local function latex(text)
  return pandoc.RawBlock("latex", text)
end

local function render(blocks)
  return pandoc.write(pandoc.Pandoc(blocks), "latex")
end

local function style_cell_text(blocks, paragraph)
  -- Pandoc typesets the note body outside the cell.
  return blocks:walk({
    traverse = "topdown",
    Plain = paragraph,
    Para = paragraph,
    Note = function(note) return note, false end,
  })
end

local function style_headers(rows)
  local function bold(block)
    block.content = pandoc.Inlines({pandoc.Strong(block.content)})
    return block
  end
  for _, row in ipairs(rows) do
    for _, cell in ipairs(row.cells) do
      cell.contents = style_cell_text(cell.contents, bold)
    end
  end
end

local closing_marks = {
  ["("] = ")", ["["] = "]", ["{"] = "}",
  ["“"] = "”", ["‘"] = "’", ["„"] = "“", ["‚"] = "‘",
  ["«"] = "»", ["»"] = "«", ["‹"] = "›", ["›"] = "‹",
}
local phrase_break = "\\penalty250\\relax\\space{}"
local phrase_slack = "\\SeminarPhraseSlack{}"
local first_word_prefix = "\\SeminarFirstWord{"

local function first_styled_word(inline)
  if not inline then return end
  if inline.t == "Str" then return inline end
  if inline.t == "Strong" or inline.t == "Emph" then
    local word = first_styled_word(inline.content[1])
    if word then return pandoc[inline.t]({word}) end
  end
end

local function measure_first_words(tbl)
  for _, colspec in ipairs(tbl.colspecs) do
    if type(colspec[2]) ~= "number" or colspec[2] <= 0 then return end
  end
  local function paragraph(block)
    local word = first_styled_word(block.content[1])
    if word then
      local printed = render({pandoc.Plain({word})}):gsub("%s+$", "")
      block.content:insert(1, pandoc.RawInline("latex", first_word_prefix .. printed .. "}"))
    end
    return block
  end
  local function apply(rows)
    for _, row in ipairs(rows) do
      for _, cell in ipairs(row.cells) do
        cell.contents = style_cell_text(cell.contents, paragraph)
      end
    end
  end
  apply(tbl.head.rows)
  for _, body in ipairs(tbl.bodies) do
    apply(body.head)
    apply(body.body)
  end
end

local function prefer_delimited_phrases(block)
  local groups, breaks = {}, {}
  local function scan(inlines, quoted)
    for index, inline in ipairs(inlines) do
      local group = groups[#groups]
      if inline.t == "Str" and not quoted then
        for position, codepoint in utf8.codes(inline.text) do
          local mark = utf8.char(codepoint)
          local following = inline.text:sub(position + #mark, position + #mark)
          -- A right single quote within a word is an apostrophe.
          local apostrophe = mark == "’" and position > 1
            and (following:match("%w") or (following:byte() or 0) >= 128)
          if group and group.close == mark and not apostrophe then
            for _, gap in ipairs(table.remove(groups).spaces) do
              breaks[#breaks + 1] = gap
            end
          elseif closing_marks[mark] then
            groups[#groups + 1] = {close = closing_marks[mark], spaces = {}}
          end
          group = groups[#groups]
        end
      elseif (inline.t == "Space" or inline.t == "SoftBreak") and (quoted or group) then
        local spaces = quoted and breaks or group.spaces
        spaces[#spaces + 1] = {inlines = inlines, index = index}
      elseif pandoc.utils.type(inline.content) == "Inlines" then
        scan(inline.content, quoted or inline.t == "Quoted")
      end
    end
  end
  local inlines = block.content
  scan(inlines)
  for _, gap in ipairs(breaks) do
    gap.inlines[gap.index] = pandoc.RawInline("latex", phrase_break)
  end
  if #breaks > 0 then inlines:insert(1, pandoc.RawInline("latex", phrase_slack)) end
  block.content = inlines
  return block
end

local function cover(meta)
  if not meta.cover then return end
  local fields = pandoc.Blocks({})
  for _, key in ipairs({"title", "author", "date", "institution", "department", "cover-content"}) do
    local value = meta[key]
    if value then
      local kind = pandoc.utils.type(value)
      if kind == "Blocks" then
        fields:extend(value)
      elseif kind == "List" then
        for _, item in ipairs(value) do fields:insert(pandoc.Para(item)) end
      else
        local inlines = value
        if key == "title" then inlines = {pandoc.Strong(value)} end
        fields:insert(pandoc.Para(inlines))
      end
    end
  end
  meta["title-meta"] = meta.title
  meta.title = nil
  if meta.author then
    meta["author-meta"] = pandoc.utils.stringify(meta.author)
    meta.author = nil
  end
  local dedicated = meta.cover == true
  return table.concat({
    dedicated and "\\pagenumbering{gobble}\\begin{titlepage}" or "\\begingroup",
    "\\begin{center}\\vspace*{1cm}",
    render(fields),
    "\\end{center}",
    dedicated and "\\end{titlepage}\\pagenumbering{arabic}" or "\\endgroup",
  }, "\n")
end

local function table_width(count, landscape)
  -- The export wrapper uses A4, 25.4 mm margins and 6 TeX pt tabcolsep.
  return ((landscape and 297 or 210) - 50.8) * 72.27 / 25.4 - 12 * (count - 1)
end

local function avoid_rounded_width_overflow(tbl)
  local total, rounded_total, widest = 0, 0, 1
  for column, spec in ipairs(tbl.colspecs) do
    local width = spec[2]
    if type(width) ~= "number" or width <= 0 then return end
    total = total + width
    rounded_total = rounded_total + math.floor(10000 * tonumber(string.format("%.4f", width)) + 0.5)
    if width > tbl.colspecs[widest][2] then widest = column end
  end
  -- Pandoc writes four decimals in LaTeX's column preamble. Correct only
  -- overflow introduced by rounding fractions that already fit the table.
  if total <= 1 + 1e-8 and rounded_total > 10000 then
    local alignment, width = table.unpack(tbl.colspecs[widest])
    local adjusted = tonumber(string.format("%.4f", width)) - (rounded_total - 10000) / 10000
    tbl.colspecs[widest] = {alignment, adjusted}
  end
end

local function compact_widths(tbl, spec)
  local count = #tbl.colspecs
  if count < 2 or #tbl.foot.rows > 0 then return end
  local lengths, estimates = {}, {}
  for column = 1, count do lengths[column], estimates[column] = 0, 0 end
  local function measure(rows, heading)
    for _, row in ipairs(rows) do
      if #row.cells ~= count then return false end
      for column, cell in ipairs(row.cells) do
        if cell.row_span ~= 1 or cell.col_span ~= 1 then return false end
        local text = pandoc.utils.stringify(cell.contents)
        local function sample(value)
          local length = utf8.len(value) or #value
          local _, wide = value:gsub("[MWmw]", "")
          lengths[column] = math.max(lengths[column], length)
          estimates[column] = math.max(estimates[column], 6.2 * length + 4 * wide)
        end
        if heading then
          for word in text:gmatch("%S+") do sample(word) end
        else
          sample(text)
        end
      end
    end
    return true
  end
  if not measure(tbl.head.rows, true) then return end
  for _, section in ipairs(tbl.bodies) do
    if section.row_head_columns > 0 or #section.head > 0
      or not measure(section.body, false) then return end
  end

  local available = table_width(count, spec.landscape)
  local widths, weights, compact_columns, compact, flexible = {}, {}, {}, 0, 0
  for column, length in ipairs(lengths) do
    if length > 0 and length <= 12 then
      -- Approximate at 11 pt with extra room for bold labels.
      compact_columns[column] = true
      widths[column] = math.max(22, estimates[column] + 3)
      compact = compact + widths[column]
    else
      local weight = spec.widths and spec.widths[column] or tbl.colspecs[column][2]
      weights[column] = type(weight) == "number" and weight > 0 and weight or 1 / count
      flexible = flexible + weights[column]
    end
  end
  if compact == 0 or flexible == 0 or compact > 0.65 * available then return nil, compact_columns end
  for column, weight in pairs(weights) do
    widths[column] = (available - compact) * weight / flexible
  end
  return widths, compact_columns
end

local function prefers_landscape(tbl, widths)
  local count = #tbl.colspecs
  if count < 4 then return false end
  local rows = {}
  for _, row in ipairs(tbl.head.rows) do rows[#rows + 1] = row end
  for _, body in ipairs(tbl.bodies) do
    if #body.head > 0 then return false end
    for _, row in ipairs(body.body) do rows[#rows + 1] = row end
  end
  for _, row in ipairs(tbl.foot.rows) do rows[#rows + 1] = row end

  local weights, total = {}, 0
  for column, colspec in ipairs(tbl.colspecs) do
    local weight = widths and widths[column] or colspec[2]
    weights[column] = type(weight) == "number" and weight > 0 and weight or 1 / count
    total = total + weights[column]
  end
  local portrait_width, landscape_width = table_width(count, false), table_width(count, true)
  local portrait, landscape = 0, 0
  for _, row in ipairs(rows) do
    if #row.cells ~= count then return false end
    local narrow, wide = 1, 1
    for column, cell in ipairs(row.cells) do
      if cell.row_span ~= 1 or cell.col_span ~= 1 then return false end
      local text = pandoc.utils.stringify(cell.contents)
      local length = utf8.len(text) or #text
      local width = weights[column] / total
      -- Approximate wrapping at 11 pt. Both candidates use the same weights.
      narrow = math.max(narrow, math.ceil(5.5 * length / (width * portrait_width)))
      wide = math.max(wide, math.ceil(5.5 * length / (width * landscape_width)))
    end
    portrait = portrait + 14 * narrow + 3
    landscape = landscape + 14 * wide + 3
  end
  return portrait >= 240 and landscape <= 0.72 * portrait
    and math.ceil(landscape / table_width(1, false)) <= math.ceil(portrait / table_width(1, true))
end

local function lead_start(blocks, index)
  -- A nearby heading and up to two short paragraphs can introduce a table.
  local chars = 0
  for previous = index - 1, math.max(1, index - 3), -1 do
    local block = blocks[previous]
    if block.t == "Header" then return previous end
    if block.t ~= "Para" then break end
    local text = pandoc.utils.stringify(block)
    chars = chars + (utf8.len(text) or #text)
    if chars > 600 then break end
  end
  return index
end

local function split_paragraph(paragraph, limit)
  local inlines, pieces = paragraph.content, pandoc.Blocks({})
  local wrapper = inlines[1]
  if #inlines == 1 and (wrapper.t == "Strong" or wrapper.t == "Emph") then
    local inner = split_paragraph(pandoc[paragraph.t](wrapper.content), limit)
    if not inner then return end
    for _, piece in ipairs(inner) do
      piece.content = {pandoc[wrapper.t](piece.content)}
    end
    return inner
  end
  local first = 1
  while first <= #inlines do
    local last, sentence, size = nil, nil, 0
    local stop = #inlines
    for index = first, #inlines do
      local inline = inlines[index]
      if (inline.t == "Space" or inline.t == "SoftBreak") and index > first then
        last = index
        local previous = inlines[index - 1]
        if size >= 0.7 * limit and previous.t == "Str" and previous.text:match("[.!?]$") then
          sentence = index
        end
      end
      local text = pandoc.utils.stringify(inline)
      size = size + ((inline.t == "Space" or inline.t == "SoftBreak") and 1
        or (utf8.len(text) or #text))
      if size > limit then
        -- Keep inline elements intact. Prefer a sentence ending near the cut.
        local boundary = sentence or last
        if not boundary then return end
        stop = boundary - 1
        break
      end
    end
    local content = pandoc.Inlines({})
    for index = first, stop do content:insert(inlines[index]) end
    pieces:insert(pandoc[paragraph.t](content))
    first = stop + 2
  end
  return pieces
end

local function paragraph_chunks(row, colspecs, width, page_height)
  local chunks, tallest, continuations = {}, 0, 0
  for column, cell in ipairs(row.cells) do
    local fraction = colspecs[column][2]
    if type(fraction) ~= "number" or fraction <= 0 then return end
    local parts, height, total = {pandoc.Blocks({})}, 0, 0
    local chars_per_line = fraction * width / 5.5
    local function estimate_height(paragraph)
      local text = pandoc.utils.stringify(paragraph)
      local length = utf8.len(text) or #text
      return 14 * math.max(1, math.ceil(length / chars_per_line)) + 4
    end
    for _, paragraph in ipairs(cell.contents) do
      if paragraph.t ~= "Plain" and paragraph.t ~= "Para" then return end
      local pieces = {paragraph}
      if estimate_height(paragraph) >= page_height then
        local limit = math.floor((0.65 * page_height - 4) / 14) * chars_per_line
        pieces = split_paragraph(paragraph, limit)
        if not pieces then return end
      end
      for _, piece in ipairs(pieces) do
        local estimate = estimate_height(piece)
        if height > 0 and height + estimate > 0.65 * page_height then
          parts[#parts + 1], height = pandoc.Blocks({}), 0
        end
        parts[#parts]:insert(piece)
        height, total = height + estimate, total + estimate
      end
    end
    chunks[column] = parts
    tallest = math.max(tallest, total)
    continuations = math.max(continuations, #parts - 1)
  end
  if tallest >= page_height and continuations > 0 then return chunks, continuations end
end

local function tall_row_candidate(tbl)
  if #tbl.bodies ~= 1 then return end
  local body = tbl.bodies[1]
  if body.row_head_columns > 0 or #body.head > 0 then return end
  local column_count = #tbl.colspecs
  local width, page_height = table_width(column_count, false), table_width(1, true)
  local candidate
  for index, row in ipairs(body.body) do
    if #row.cells ~= column_count then return end
    for _, cell in ipairs(row.cells) do
      if cell.row_span ~= 1 or cell.col_span ~= 1 then return end
    end
    local chunks, continuations = paragraph_chunks(row, tbl.colspecs, width, page_height)
    if chunks then
      -- One native and one continuation variant per table.
      if candidate then return end
      candidate = {index = index, chunks = chunks, continuations = continuations}
    end
  end
  return candidate
end

local measurable_inline = {
  Str = true, Space = true, SoftBreak = true, LineBreak = true,
  Emph = true, Strong = true, Underline = true, Strikeout = true,
  Superscript = true, Subscript = true, SmallCaps = true, Quoted = true,
  Code = true,
}

local function safe_measurement_content(blocks, allow_links)
  local safe = true
  blocks:walk({
    Block = function(block)
      if block.t ~= "Plain" and block.t ~= "Para" then safe = false end
    end,
    Inline = function(inline)
      if not measurable_inline[inline.t]
        and not (inline.t == "Span" and inline.identifier == "")
        and not (allow_links and inline.t == "Link" and inline.identifier == "")
        and not (inline.t == "RawInline" and inline.format == "latex"
          and (inline.text == phrase_break or inline.text == phrase_slack
            or inline.text:sub(1, #first_word_prefix) == first_word_prefix)) then
        safe = false
      end
    end,
  })
  return safe
end

local function simple_table_cells(tbl, allow_links)
  if #tbl.bodies ~= 1 or #tbl.head.rows ~= 1 or #tbl.foot.rows > 0 then return end
  local body = tbl.bodies[1]
  if body.row_head_columns > 0 or #body.head > 0 then return end
  for _, rows in ipairs({tbl.head.rows, body.body}) do
    for _, row in ipairs(rows) do
      for _, cell in ipairs(row.cells) do
        if cell.row_span ~= 1 or cell.col_span ~= 1
          or not safe_measurement_content(cell.contents, allow_links) then return end
      end
    end
  end
  return true
end

local function can_measure_table(tbl, allow_links)
  return tbl.identifier == "" and not tbl.caption.short and #tbl.caption.long == 0
    and simple_table_cells(tbl, allow_links)
end

local function measurement_tabular(tbl, allow_links)
  if not can_measure_table(tbl, allow_links) then return end
  -- Reuse Pandoc's column preamble and rows. If its writer changes the
  -- longtable structure, skip measurement and let the original table flow.
  local source = render({tbl})
  local head, foot, rows = source:match(
    "\\begin{longtable}%[%](.-)\\endhead%s*(.-)\\endlastfoot%s*(.-)\\end{longtable}")
  if not head or head:find("\\endfirsthead", 1, true)
    or not foot:match("^\\bottomrule\\noalign{}%s*$") then return end
  return "\\begin{tabular}" .. head .. rows .. foot .. "\\end{tabular}"
end

local function short_table(tbl)
  return #tbl.bodies == 1 and #tbl.bodies[1].body <= 6
end

local function short_table_measurement(tbl)
  if not short_table(tbl) then return end
  if #tbl.caption.long > 0 and not tbl.caption.short
    and safe_measurement_content(tbl.caption.long) and simple_table_cells(tbl) then
    return latex(("\\SeminarReserveCaptionedTable{%d}"):format(#tbl.bodies[1].body))
  end
  local tabular = measurement_tabular(tbl)
  if tabular then return latex("\\SeminarReserveTable{" .. tabular .. "}") end
end

local function natural_width_fallback(tbl)
  local count = #tbl.colspecs
  if count < 2 then return end
  for _, colspec in ipairs(tbl.colspecs) do
    if type(colspec[2]) == "number" then return end
  end
  if not safe_measurement_content(tbl.caption.long) then return end
  if tbl.caption.short and not safe_measurement_content(pandoc.Blocks({pandoc.Plain(tbl.caption.short)})) then
    return
  end

  -- The natural-width probe suppresses hyperlinks and omits the caption and label.
  local probe = tbl:clone()
  probe.identifier = ""
  probe.caption = pandoc.Caption({})
  local tabular = measurement_tabular(probe, true)
  if not tabular then return end

  local wrapped = tbl:clone()
  local widths = compact_widths(tbl, {})
  local total = 0
  for _, width in ipairs(widths or {}) do total = total + width end
  for column, colspec in ipairs(wrapped.colspecs) do
    wrapped.colspecs[column] = {colspec[1], widths and widths[column] / total or 1 / count}
  end
  avoid_rounded_width_overflow(wrapped)
  return {
    latex("\\SeminarMeasureNaturalWidth{" .. tabular .. "}\\ifSeminarWideTable"),
    wrapped, latex("\\else"), tbl, latex("\\fi"),
  }
end

local function fit_section_tables(section)
  local blocks = pandoc.Blocks({})
  for _, block in ipairs(section.content) do
    local fallback
    if block.t == "Div" then
      fit_section_tables(block)
    elseif block.t == "Table" then
      fallback = natural_width_fallback(block)
    end
    blocks:extend(fallback or {block})
  end
  section.content = blocks
end

local function measured_tall_row(tbl)
  local candidate = tall_row_candidate(tbl)
  if not candidate or not can_measure_table(tbl) then return end
  local probe = tbl:clone()
  probe.bodies[1].body = {tbl.bodies[1].body[candidate.index]}
  local tabular = measurement_tabular(probe)
  if not tabular then return end

  local alternate = tbl:clone()
  local rows = alternate.bodies[1].body
  local row = rows[candidate.index]
  for column, cell in ipairs(row.cells) do
    cell.contents = candidate.chunks[column][1]
  end
  for part = 2, candidate.continuations + 1 do
    local cells = pandoc.List()
    for column, cell in ipairs(row.cells) do
      cells:insert(pandoc.Cell(candidate.chunks[column][part] or {}, cell.alignment))
    end
    rows:insert(candidate.index + part - 1, pandoc.Row(cells))
  end
  return tabular, alternate
end

local function width_trial_tabular(tbl)
  local source = measurement_tabular(tbl)
  if not source or source:match("\\[Vv][Ee]?[Rr][Bb]") or source:find("\\lstinline", 1, true) then return end
  local result, columns = source:gsub("(>{\\%a+\\arraybackslash})(p%b{})", function(alignment, size)
    return alignment:sub(1, -2) .. "\\SeminarWidthStartCell}" .. size .. "<{\\SeminarWidthEndCell}"
  end)
  if columns ~= #tbl.colspecs then return end
  -- Pandoc may wrap header cells in minipages. Check their paragraphs
  -- at the inner line width as well.
  local starts, ends
  result, starts = result:gsub("(\\begin{minipage}%[b%]{\\linewidth}\\%a+)", "%1\\SeminarWidthStartCell ")
  result, ends = result:gsub("\\end{minipage}", "\\SeminarWidthEndCell\\end{minipage}")
  if starts ~= ends then return end
  return result
end

local function measured_width_choices(tbl, spec)
  if #tbl.colspecs < 3 or not spec.compact_columns or not can_measure_table(tbl) then return end
  local body = tbl.bodies[1].body
  if #body == 0 then return end
  local basis, total, root_total, available = {}, 0, 0, 0
  for i, colspec in ipairs(tbl.colspecs) do
    if type(colspec[2]) ~= "number" then return end
    local volume = 0
    for _, row in ipairs(body) do
      local text = pandoc.utils.stringify(row.cells[i].contents)
      volume = volume + (utf8.len(text) or #text)
    end
    if not spec.compact_columns[i] and volume > 0 then
      basis[i] = volume
      total = total + volume
      root_total = root_total + math.sqrt(volume)
      available = available + colspec[2]
    end
  end
  if total == 0 then return end
  -- Keep compact columns fixed. Try the volume and square-root-of-volume
  -- distributions used by the Typst template for the remaining width.
  local choices = {}
  for alternative = 1, 2 do
    local candidate = tbl:clone()
    local changed = false
    for i, colspec in ipairs(tbl.colspecs) do
      if basis[i] then
        local share = alternative == 1 and math.sqrt(basis[i]) / root_total or basis[i] / total
        local width = available * share
        changed = changed or math.abs(width - colspec[2]) >= .0001
        candidate.colspecs[i] = {colspec[1], width}
      end
    end
    if changed then
      avoid_rounded_width_overflow(candidate)
      choices[#choices + 1] = candidate
    end
  end
  if #choices == 0 then return end
  table.insert(choices, 1, tbl)
  local probes = {latex("\\SeminarWidthReset")}
  for index, choice in ipairs(choices) do
    local tabular = width_trial_tabular(choice)
    if not tabular then return end
    probes[#probes + 1] = latex(("\\SeminarWidthMeasure{%d}{%s}"):format(index - 1, tabular))
  end
  probes[#probes + 1] = latex("\\ifcase\\SeminarWidthChoice")
  for index, choice in ipairs(choices) do
    if index > 1 then probes[#probes + 1] = latex("\\or") end
    if not spec.landscape then
      local reservation = short_table_measurement(choice)
      if reservation then probes[#probes + 1] = reservation end
    end
    probes[#probes + 1] = choice
  end
  probes[#probes + 1] = latex("\\fi")
  return probes
end

local function read_profile()
  local profile_path = os.getenv("SEMINAR_LATEX_PROFILE")
  if not profile_path or profile_path == "" then return {} end
  local file = assert(io.open(profile_path, "r"))
  local contents = file:read("*a")
  file:close()
  local profile = pandoc.json.decode(contents)
  assert(profile ~= nil, "invalid JSON layout profile " .. profile_path)
  assert(type(profile) == "table", "layout profile must be an object keyed by table ordinal")
  for index, spec in pairs(profile) do
    assert(type(index) == "string" and index:match("^[1-9]%d*$") and type(spec) == "table",
      "layout profile entries must be objects keyed by positive table ordinal")
    assert(spec.landscape == nil or type(spec.landscape) == "boolean",
      "landscape must be a boolean in table " .. index)
    for _, key in ipairs({"lead", "reserve_pt"}) do
      local value = spec[key]
      assert(value == nil or (type(value) == "number" and value >= 0 and value % 1 == 0),
        key .. " must be a nonnegative integer in table " .. index)
    end
    if spec.widths ~= nil then
      assert(type(spec.widths) == "table" and #spec.widths > 0,
        "widths must be a nonempty array in table " .. index)
      for _, width in ipairs(spec.widths) do
        assert(type(width) == "number" and width > 0 and width < math.huge,
          "widths must be finite and positive in table " .. index)
      end
    end
  end
  return profile
end

local function prepare_table(block, spec)
  style_headers(block.head.rows)
  for _, body in ipairs(block.bodies) do
    style_headers(body.head)
  end
  assert(not spec.widths or #spec.widths == #block.colspecs,
    "profile column count differs from source")
  local widths, compact_columns = compact_widths(block, spec)
  widths = widths or spec.widths
  spec.compact_columns = compact_columns
  if widths then
    local total = 0
    for _, width in ipairs(widths) do total = total + width end
    for column, width in ipairs(widths) do
      block.colspecs[column] = {block.colspecs[column][1], width / total}
    end
  end
  avoid_rounded_width_overflow(block)
  measure_first_words(block)
  for _, body in ipairs(block.bodies) do
    for _, row in ipairs(body.body) do
      for _, cell in ipairs(row.cells) do
        cell.contents = style_cell_text(cell.contents, prefer_delimited_phrases)
      end
    end
  end
end

function Pandoc(doc)
  local profile = read_profile()
  local choose_layout = next(profile) == nil
  local tables, starts, ordinal = {}, {}, 0
  for index, block in ipairs(doc.blocks) do
    if block.t == "Div" then
      fit_section_tables(block)
    elseif block.t == "Table" then
      ordinal = ordinal + 1
      local spec = profile[tostring(ordinal)] or {}
      if spec.landscape == nil and not spec.reserve_pt then
        spec.landscape = prefers_landscape(block, spec.widths)
      end
      if spec.landscape and choose_layout and short_table(block) then
        local portrait = block:clone()
        prepare_table(portrait, {})
        spec.portrait_probe = width_trial_tabular(portrait)
        if spec.portrait_probe then spec.portrait_table = portrait end
      end
      prepare_table(block, spec)
      if spec.landscape then
        local first = spec.lead and index - spec.lead or lead_start(doc.blocks, index)
        assert(first > 0 and not starts[first], "invalid landscape lead-in")
        starts[first] = spec
      end
      tables[index] = spec
    end
  end

  local blocks = pandoc.Blocks({})
  local cover_source = cover(doc.meta)
  if FORMAT:match("[^/\\\\]+$") == "seminar-latex.lua" then
    doc.meta["seminar-latex-cover"] = cover_source
  elseif cover_source then
    blocks:insert(latex(cover_source))
  end
  for index, block in ipairs(doc.blocks) do
    local start = starts[index]
    if start then
      if start.portrait_probe then
        blocks:insert(latex("\\SeminarTryPortrait{" .. start.portrait_probe
          .. "}\\ifSeminarPortrait\\else"))
      end
      blocks:insert(latex("\\begin{landscape}"))
      if start.portrait_probe then blocks:insert(latex("\\fi")) end
    end
    local spec = tables[index]
    if spec and spec.portrait_table then
      blocks:insert(latex("\\ifSeminarPortrait\\Needspace{\\SeminarPortraitSpace}"))
      blocks:insert(spec.portrait_table)
      blocks:insert(latex("\\else"))
    end
    local tabular, alternate
    if spec and not spec.landscape and not spec.reserve_pt then
      tabular, alternate = measured_tall_row(block)
    end
    local choices = choose_layout and spec and not alternate and measured_width_choices(block, spec)
    if choices then
      blocks:extend(choices)
    elseif alternate then
      blocks:insert(latex("\\SeminarMeasureRow{" .. tabular .. "}\\ifSeminarTallRow"))
      blocks:insert(alternate)
      blocks:insert(latex("\\else"))
    elseif spec and spec.reserve_pt then
      blocks:insert(latex(("\\par\\Needspace{%dpt}"):format(spec.reserve_pt)))
    elseif spec and not spec.landscape then
      local measurement = short_table_measurement(block)
      if measurement then blocks:insert(measurement) end
    end
    if not choices then
      local fallback = choose_layout and spec and not alternate and natural_width_fallback(block)
      blocks:extend(fallback or {block})
    end
    if alternate then blocks:insert(latex("\\fi")) end
    if spec and spec.landscape then blocks:insert(latex("\\end{landscape}")) end
    if spec and spec.portrait_table then blocks:insert(latex("\\fi")) end
  end
  doc.blocks = blocks
  return doc
end
