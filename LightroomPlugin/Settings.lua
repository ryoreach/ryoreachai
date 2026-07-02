--[[
Settings.lua: User preferences and configuration management
]]

local LrPrefs = import "LrPrefs"
local LrDialogs = import "LrDialogs"
local LrLogger = import "LrLogger"
local JSON = require "JSON"
local LrFileUtils = import "LrFileUtils"
local LrPathUtils = import "LrPathUtils"

local logger = LrLogger("RyoreachAI-Settings")
logger:enable("logfile")

local Settings = {}

Settings.DEFAULTS = {
    -- Backend Connection
    backend_host = "127.0.0.1",
    backend_port = "8765",
    use_https = false,
    connection_timeout = 300,

    -- Authentication
    auth_token = "",
    refresh_token = "",
    username = "",

    -- AI Settings
    ai_auto_edit = true,
    ai_scene_detection = true,
    ai_masking = true,
    ai_culling = true,
    ai_generative = true,
    gpu_acceleration = false,

    -- UI Settings
    theme = "dark",
    panel_position = "right",
    show_tooltips = true,
    show_progress_bars = true,
    show_notifications = true,
    language = "en",

    -- Editing Defaults
    default_exposure = 0.0,
    default_contrast = 0,
    default_saturation = 0,
    default_clarity = 0,
    default_dehaze = 0,
    default_vibrance = 0,
    default_sharpening = 25,
    default_noise_reduction = 10,

    -- Batch Processing
    batch_size = 10,
    batch_delay_ms = 500,
    auto_export_after_edit = false,
    export_format = "jpeg",
    export_quality = 95,

    -- License
    license_key = "",
    license_tier = "free",

    -- Updates
    auto_check_updates = true,
    auto_update = false,
    last_update_check = "",

    -- Presets
    recent_presets_count = 5,
    favorite_edits = {},

    -- Advanced
    debug_mode = false,
    log_level = "info",
    max_cache_size_mb = 500,
}

function Settings.load()
    local prefs = LrPrefs.prefsForPlugin()
    local loaded = {}

    for key, defaultValue in pairs(Settings.DEFAULTS) do
        local value = prefs[key]
        if value == nil then
            loaded[key] = defaultValue
        else
            loaded[key] = value
        end
    end

    Settings._data = loaded
    return loaded
end

function Settings.save(key, value)
    if not Settings._data then
        Settings.load()
    end

    local prefs = LrPrefs.prefsForPlugin()
    Settings._data[key] = value
    prefs[key] = value

    logger:info("Setting saved: " .. key .. " = " .. tostring(value))
end

function Settings.saveMultiple(settings)
    for key, value in pairs(settings) do
        Settings.save(key, value)
    end
end

function Settings.get(key)
    if not Settings._data then
        Settings.load()
    end
    return Settings._data and Settings._data[key] or Settings.DEFAULTS[key]
end

function Settings.reset()
    local prefs = LrPrefs.prefsForPlugin()
    for key, defaultValue in pairs(Settings.DEFAULTS) do
        prefs[key] = nil
    end
    Settings._data = nil
    Settings.load()
    LrDialogs.message("Ryoreach AI", "Settings have been reset to defaults.")
end

function Settings.getBackendUrl()
    local host = Settings.get("backend_host")
    local port = Settings.get("backend_port")
    local useHttps = Settings.get("use_https")
    local protocol = useHttps and "https" or "http"
    return protocol .. "://" .. host .. ":" .. port
end

function Settings.getAuthHeaders()
    local token = Settings.get("auth_token")
    if token and #token > 0 then
        return {
            ["Authorization"] = "Bearer " .. token,
        }
    end
    return {}
end

function Settings.isAuthenticated()
    local token = Settings.get("auth_token")
    return token and #token > 0
end

function Settings.clearAuth()
    Settings.save("auth_token", "")
    Settings.save("refresh_token", "")
    Settings.save("username", "")
end

function Settings.exportToFile(filePath)
    local prefs = LrPrefs.prefsForPlugin()
    local data = {}

    for key in pairs(Settings.DEFAULTS) do
        data[key] = prefs[key]
    end

    local json = JSON:jsonEncode(data)
    local file, err = io.open(filePath, "w")
    if file then
        file:write(json)
        file:close()
        return true
    end
    return false, err
end

function Settings.importFromFile(filePath)
    local file, err = io.open(filePath, "r")
    if not file then
        return false, err
    end

    local content = file:read("*all")
    file:close()

    local success, data = pcall(function()
        return JSON:jsonDecode(content)
    end)

    if success and data then
        Settings.saveMultiple(data)
        return true
    end
    return false, "Invalid settings file"
end

-- Initialize
Settings._data = nil

return Settings
