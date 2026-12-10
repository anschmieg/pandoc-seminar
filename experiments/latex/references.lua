-- Recognize the documented Typst inline reference form for numbered targets.
function Pandoc(doc)
  local targets = {}
  local function collect(element)
    local id = element.identifier
    if id ~= "" then
      local caption = element.caption
      local numbered = #caption.long > 0 or (caption.short ~= nil and #caption.short > 0)
      targets[id] = targets[id] == nil and numbered
    end
  end
  doc:walk({Figure = collect, Table = collect})
  if next(targets) == nil then return end

  return doc:walk({
    RawInline = function(inline)
      if inline.format ~= "typst" then return end
      local id = inline.text:match("^@([A-Za-z0-9][A-Za-z0-9_.:%-]*)$")
      if id and targets[id] then
        return pandoc.RawInline("latex", "\\autoref{" .. id .. "}")
      end
    end,
  })
end
