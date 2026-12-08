local function available(value)
  local source = pandoc.utils.stringify(value)
  if source:match('^%a[%w+.-]*://') then
    return true
  end
  local found = pcall(pandoc.mediabag.fetch, source)
  return found
end

local function warn_missing(field, value)
  io.stderr:write('[WARNING] Seminar: missing ', field, ' file ', pandoc.utils.stringify(value), '\n')
end

function Meta(meta)
  if meta.bibliography ~= nil then
    local is_list = pandoc.utils.type(meta.bibliography) == 'List'
    local files = is_list and meta.bibliography or {meta.bibliography}
    local retained = pandoc.List()
    for _, file in ipairs(files) do
      if available(file) then
        retained:insert(file)
      else
        warn_missing('bibliography', file)
      end
    end
    if #retained == 0 then
      meta.bibliography = nil
    else
      meta.bibliography = is_list and retained or retained[1]
    end
  end

  if meta.csl ~= nil and not available(meta.csl) then
    local data_dir = PANDOC_STATE.user_data_dir
    local source = pandoc.utils.stringify(meta.csl)
    local installed = data_dir and io.open(pandoc.path.join{data_dir, 'csl', source}, 'r')
    if installed then
      installed:close()
    else
      warn_missing('CSL', meta.csl)
      meta.csl = nil
    end
  end
  return meta
end
