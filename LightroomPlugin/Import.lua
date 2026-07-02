--[[
Import.lua: AI-enhanced photo import functionality
]]

local LrDialogs = import "LrDialogs"
local LrLogger = import "LrLogger"
local LrProgressScope = import "LrProgressScope"
local LrFunctionContext = import "LrFunctionContext"
local LrTasks = import "LrTasks"
local LrFileUtils = import "LrFileUtils"
local LrPathUtils = import "LrPathUtils"

local Http = require "HTTP"
local Settings = require "Settings"

local logger = LrLogger("RyoreachAI-Import")
logger:enable("logfile")

local Import = {}

function Import.processImportedPhotos(functionContext, importContext, photos)
    logger:info("Processing " .. #photos .. " imported photos")
    local settings = Settings.load()
    local autoDetect = settings.ai_scene_detection or true

    if not autoDetect then
        return true
    end

    LrFunctionContext.callWithContext("importProcessing", function(context)
        local progressScope = LrProgressScope(context, "Ryoreach AI Import Analysis")
        progressScope:setPortion("ofTotal", #photos)

        for i, photo in ipairs(photos) do
            if progressScope:isCanceled() then
                break
            end

            progressScope:setCaption("Analyzing photo " .. i .. " of " .. #photos)
            progressScope:setProgress(i / #photos)

            local photoInfo = photo:getRawData("path")
            if photoInfo then
                local photoId = tostring(photo:getId())
                Http.detectScene(photoId)
                logger:info("Scene detection completed for imported photo: " .. photoId)
            end

            LrTasks.sleep(50)
        end

        progressScope:done()
    end)

    return true
end

function Import.postProcessImportedPhotos(functionContext, importContext, photos)
    logger:info("Post-processing imported photos")
    return true
end

function Import.getImportPreset()
    return {
        title = "Ryoreach AI Import",
        file = "Import.lua",
        allowMetadata = true,
        allowKeywords = true,
    }
end

return Import
