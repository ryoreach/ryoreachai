--[[
HTTP.lua: HTTP client for communicating with the Ryoreach AI Backend
]]

local LrHttp = import "LrHttp"
local LrLogger = import "LrLogger"
local LrDialogs = import "LrDialogs"
local JSON = require "JSON"

local logger = LrLogger("RyoreachAI-Http")
logger:enable("logfile")

local Http = {}

Http.BASE_URL = "http://127.0.0.1:8765"
Http.TIMEOUT_SECONDS = 300
Http.MAX_RETRIES = 3
Http.RETRY_DELAY_MS = 1000

function Http.setBaseUrl(url)
    Http.BASE_URL = url
end

function Http.setTimeout(seconds)
    Http.TIMEOUT_SECONDS = seconds
end

function Http._makeRequest(method, endpoint, body, headers)
    local url = Http.BASE_URL .. endpoint
    local requestHeaders = {
        ["Content-Type"] = "application/json",
        ["Accept"] = "application/json",
        ["User-Agent"] = "RyoreachAI-Lightroom-Plugin/1.0",
    }

    if headers then
        for k, v in pairs(headers) do
            requestHeaders[k] = v
        end
    end

    local options = {
        method = method,
        headers = requestHeaders,
        body = body and JSON:jsonEncode(body) or nil,
        timeout = Http.TIMEOUT_SECONDS,
    }

    local retries = 0
    while retries <= Http.MAX_RETRIES do
        local success, result = pcall(function()
            return LrHttp.request(url, options)
        end)

        if success and result then
            local statusCode = result.statusCode or result.status
            local responseBody = result.body or result.content

            if statusCode and statusCode >= 200 and statusCode < 300 then
                if responseBody and #responseBody > 0 then
                    local decoded, decodeErr = pcall(function()
                        return JSON:jsonDecode(responseBody)
                    end)
                    if decoded then
                        return decoded
                    end
                    return responseBody
                end
                return {}
            end

            if statusCode == 401 then
                LrDialogs.message("Ryoreach AI", "Authentication failed. Please log in again.")
                return nil
            end

            if statusCode == 503 or statusCode == 502 then
                retries = retries + 1
                if retries <= Http.MAX_RETRIES then
                    LrDialogs.showBezel("Ryoreach AI: Retrying request... (" .. retries .. "/" .. Http.MAX_RETRIES .. ")")
                    LrDialogs.sleep(Http.RETRY_DELAY_MS)
                else
                    LrDialogs.message("Ryoreach AI", "Server unavailable after " .. Http.MAX_RETRIES .. " retries.")
                    return nil
                end
            else
                logger:warning("HTTP " .. statusCode .. " on " .. method .. " " .. endpoint)
                return nil
            end
        else
            retries = retries + 1
            if retries <= Http.MAX_RETRIES then
                logger:info("Retrying request (" .. retries .. "/" .. Http.MAX_RETRIES .. ")")
                LrDialogs.sleep(Http.RETRY_DELAY_MS)
            else
                logger:error("Request failed after retries: " .. tostring(result))
                LrDialogs.message("Ryoreach AI",
                    "Cannot connect to Ryoreach AI backend.\n\n" ..
                    "Please ensure the backend is running on " .. Http.BASE_URL .. "\n\n" ..
                    "Error: " .. tostring(result))
                return nil
            end
        end
    end

    return nil
end

function Http.get(endpoint, headers)
    return Http._makeRequest("GET", endpoint, nil, headers)
end

function Http.post(endpoint, body, headers)
    return Http._makeRequest("POST", endpoint, body, headers)
end

function Http.put(endpoint, body, headers)
    return Http._makeRequest("PUT", endpoint, body, headers)
end

function Http.patch(endpoint, body, headers)
    return Http._makeRequest("PATCH", endpoint, body, headers)
end

function Http.delete(endpoint, headers)
    return Http._makeRequest("DELETE", endpoint, nil, headers)
end

-- Health check
function Http.ping()
    local result = Http._makeRequest("GET", "/health", nil, nil)
    return result ~= nil
end

-- AI Auto Edit
function Http.autoEdit(photoId)
    return Http.post("/api/v1/ai/auto/" .. photoId)
end

function Http.oneClickEnhance(photoId)
    return Http.post("/api/v1/ai/auto/oneclick/" .. photoId)
end

function Http.specializedEnhance(photoId, style)
    return Http.post("/api/v1/ai/auto/specialized/" .. photoId, { style = style })
end

-- AI Detection
function Http.detectScene(photoId)
    return Http.post("/api/v1/ai/detect/scene/" .. photoId)
end

function Http.detectObjects(photoId)
    return Http.post("/api/v1/ai/detect/objects/" .. photoId)
end

-- AI Masking
function Http.generateMasks(photoId, maskTypes)
    return Http.post("/api/v1/ai/mask/generate/" .. photoId, {
        mask_types = maskTypes,
    })
end

-- Generative AI
function Http.generateCaption(photoId, style)
    return Http.post("/api/v1/ai/generative/generate", {
        photo_id = photoId,
        content_type = "caption",
        style = style,
    })
end

function Http.generateKeywords(photoId)
    return Http.post("/api/v1/ai/generative/generate", {
        photo_id = photoId,
        content_type = "keywords",
    })
end

function Http.generateInstagramCaption(photoId)
    return Http.post("/api/v1/ai/generative/generate", {
        photo_id = photoId,
        content_type = "instagram_caption",
    })
end

-- Photo Culling
function Http.analyzePhoto(photoId)
    return Http.post("/api/v1/ai/culling/analyze/" .. photoId)
end

-- Batch Processing
function Http.batchEdit(photoIds, parameters)
    return Http.post("/api/v1/batch/edit", {
        photo_ids = photoIds,
        parameters = parameters,
    })
end

function Http.getBatchJobStatus(jobId)
    return Http.get("/api/v1/batch/jobs/" .. jobId)
end

-- Search
function Http.searchPhotos(query, page, pageSize)
    return Http.post("/api/v1/search/photos", {
        query = query,
        page = page or 1,
        page_size = pageSize or 50,
    })
end

function Http.naturalLanguageSearch(query)
    return Http.post("/api/v1/search/natural", { query = query })
end

-- Presets
function Http.getPresets()
    return Http.get("/api/v1/presets")
end

function Http.applyPreset(presetId, photoId)
    return Http.post("/api/v1/presets/" .. presetId .. "/apply/" .. photoId)
end

-- Photos
function Http.getPhotos(page, pageSize)
    return Http.get("/api/v1/photos?page=" .. (page or 1) .. "&page_size=" .. (pageSize or 50))
end

function Http.getPhoto(photoId)
    return Http.get("/api/v1/photos/" .. photoId)
end

function Http.updatePhoto(photoId, data)
    return Http.patch("/api/v1/photos/" .. photoId, data)
end

-- License
function Http.getLicenseStatus()
    return Http.get("/api/v1/license/status")
end

function Http.activateLicense(licenseKey, userId)
    return Http.post("/api/v1/license/activate", {
        license_key = licenseKey,
        user_id = userId,
    })
end

return Http
