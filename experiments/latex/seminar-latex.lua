Template = pandoc.template.default("latex")

function Writer(doc, options)
  local cover = doc.meta["seminar-latex-cover"]
  doc.meta["seminar-latex-cover"] = nil
  if cover then
    local variables = options.variables
    local includes = variables["include-before"]
    if includes then
      -- Pandoc gives template variables from -B precedence over metadata.
      if type(includes) ~= "table" then includes = {includes} end
      table.insert(includes, 1, pandoc.layout.literal(cover))
      variables["include-before"] = includes
      options.variables = variables
    else
      includes = doc.meta["include-before"]
      if pandoc.utils.type(includes) ~= "List" then
        includes = pandoc.MetaList({includes})
      end
      includes:insert(1, pandoc.MetaBlocks({pandoc.RawBlock("latex", cover)}))
      doc.meta["include-before"] = includes
    end
  end
  return pandoc.write(doc, "latex", options)
end
