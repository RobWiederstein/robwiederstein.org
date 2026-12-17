-- Load images below the first one only when the reader scrolls near them.
local first = true

function Image(img)
  if first then
    first = false
    return img
  end
  img.attributes['loading'] = 'lazy'
  img.attributes['decoding'] = 'async'
  return img
end
