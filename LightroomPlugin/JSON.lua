local JSON = {}

function JSON:jsonEncode(obj)
    local function encode(val, depth)
        depth = depth or 0
        local t = type(val)
        if t == "nil" then
            return "null"
        elseif t == "boolean" then
            return tostring(val)
        elseif t == "number" then
            if val ~= val then
                return "null"
            end
            return tostring(val)
        elseif t == "string" then
            return '"' .. val:gsub('\\', '\\\\'):gsub('"', '\\"'):gsub('\n', '\\n'):gsub('\r', '\\r'):gsub('\t', '\\t') .. '"'
        elseif t == "table" then
            if depth > 100 then
                return "null"
            end
            local isArray = true
            local maxKey = 0
            for k in pairs(val) do
                if type(k) == "number" and k >= 1 and math.floor(k) == k then
                    if k > maxKey then maxKey = k end
                else
                    isArray = false
                    break
                end
            end
            if isArray then
                local parts = {}
                for i = 1, maxKey do
                    parts[i] = encode(val[i], depth + 1)
                end
                return "[" .. table.concat(parts, ",") .. "]"
            else
                local parts = {}
                local keys = {}
                for k in pairs(val) do
                    keys[#keys + 1] = k
                end
                table.sort(keys)
                for i, k in ipairs(keys) do
                    parts[i] = encode(k, depth + 1) .. ":" .. encode(val[k], depth + 1)
                end
                return "{" .. table.concat(parts, ",") .. "}"
            end
        else
            return "null"
        end
    end
    return encode(obj)
end

function JSON:jsonDecode(str)
    if not str or #str == 0 then
        return nil
    end
    local pos = 1
    local function skipWhitespace()
        while pos <= #str do
            local c = str:sub(pos, pos)
            if c == ' ' or c == '\t' or c == '\n' or c == '\r' then
                pos = pos + 1
            else
                break
            end
        end
    end
    local function decodeValue()
        skipWhitespace()
        if pos > #str then
            return nil
        end
        local c = str:sub(pos, pos)
        if c == '"' then
            pos = pos + 1
            local s = {}
            while pos <= #str do
                local ch = str:sub(pos, pos)
                pos = pos + 1
                if ch == '"' then
                    return table.concat(s)
                elseif ch == '\\' then
                    local esc = str:sub(pos, pos)
                    pos = pos + 1
                    if esc == '"' then s[#s + 1] = '"'
                    elseif esc == '\\' then s[#s + 1] = '\\'
                    elseif esc == '/' then s[#s + 1] = '/'
                    elseif esc == 'b' then s[#s + 1] = '\b'
                    elseif esc == 'f' then s[#s + 1] = '\f'
                    elseif esc == 'n' then s[#s + 1] = '\n'
                    elseif esc == 'r' then s[#s + 1] = '\r'
                    elseif esc == 't' then s[#s + 1] = '\t'
                    elseif esc == 'u' then
                        local hex = str:sub(pos, pos + 3)
                        pos = pos + 4
                        local cp = tonumber(hex, 16)
                        if cp then
                            s[#s + 1] = utf8 and utf8.char(cp) or string.char(cp)
                        end
                    else
                        s[#s + 1] = esc
                    end
                else
                    s[#s + 1] = ch
                end
            end
            return nil
        elseif c == '{' then
            pos = pos + 1
            local obj = {}
            skipWhitespace()
            if str:sub(pos, pos) == '}' then
                pos = pos + 1
                return obj
            end
            while pos <= #str do
                skipWhitespace()
                local key = decodeValue()
                if not key then break end
                skipWhitespace()
                if str:sub(pos, pos) ~= ':' then break end
                pos = pos + 1
                local val = decodeValue()
                if val ~= nil then
                    obj[key] = val
                end
                skipWhitespace()
                local sep = str:sub(pos, pos)
                if sep == '}' then
                    pos = pos + 1
                    return obj
                elseif sep == ',' then
                    pos = pos + 1
                else
                    break
                end
            end
            return nil
        elseif c == '[' then
            pos = pos + 1
            local arr = {}
            local idx = 1
            skipWhitespace()
            if str:sub(pos, pos) == ']' then
                pos = pos + 1
                return arr
            end
            while pos <= #str do
                local val = decodeValue()
                if val == nil then break end
                arr[idx] = val
                idx = idx + 1
                skipWhitespace()
                local sep = str:sub(pos, pos)
                if sep == ']' then
                    pos = pos + 1
                    return arr
                elseif sep == ',' then
                    pos = pos + 1
                else
                    break
                end
            end
            return nil
        elseif c == 't' then
            if str:sub(pos, pos + 3) == 'true' then
                pos = pos + 4
                return true
            end
            return nil
        elseif c == 'f' then
            if str:sub(pos, pos + 4) == 'false' then
                pos = pos + 5
                return false
            end
            return nil
        elseif c == 'n' then
            if str:sub(pos, pos + 3) == 'null' then
                pos = pos + 4
                return nil
            end
            return nil
        elseif c == '-' or (c >= '0' and c <= '9') then
            local start = pos
            if c == '-' then pos = pos + 1 end
            while pos <= #str do
                local d = str:sub(pos, pos)
                if d >= '0' and d <= '9' then
                    pos = pos + 1
                else
                    break
                end
            end
            if pos <= #str and str:sub(pos, pos) == '.' then
                pos = pos + 1
                while pos <= #str do
                    local d = str:sub(pos, pos)
                    if d >= '0' and d <= '9' then
                        pos = pos + 1
                    else
                        break
                    end
                end
            end
            if pos <= #str and (str:sub(pos, pos) == 'e' or str:sub(pos, pos) == 'E') then
                pos = pos + 1
                if str:sub(pos, pos) == '+' or str:sub(pos, pos) == '-' then pos = pos + 1 end
                while pos <= #str do
                    local d = str:sub(pos, pos)
                    if d >= '0' and d <= '9' then
                        pos = pos + 1
                    else
                        break
                    end
                end
            end
            local numStr = str:sub(start, pos - 1)
            local num = tonumber(numStr)
            return num
        end
        return nil
    end
    local result = decodeValue()
    return result
end

return JSON
