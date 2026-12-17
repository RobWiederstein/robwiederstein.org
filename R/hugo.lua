-- Tidy blogdown HTML for Quarto: drop section wrappers but keep their
-- ids on the heading, and unwrap headings that link to themselves.
function Div(d)
  if d.classes:includes('section') then
    local h = d.content[1]
    if h and h.t == 'Header' and d.identifier ~= '' then
      h.identifier = d.identifier
    end
    return d.content
  end
end

function Header(h)
  local c = h.content
  if #c == 1 and c[1].t == 'Link' and c[1].target:sub(1, 1) == '#' then
    h.content = c[1].content
  end
  return h
end
