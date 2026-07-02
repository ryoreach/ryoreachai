--[[
Export.lua: AI-enhanced photo export functionality
]]

local LrExportContext = import "LrExportContext"
local LrDialogs = import "LrDialogs"
local LrLogger = import "LrLogger"
local LrProgressScope = import "LrProgressScope"
local LrFunctionContext = import "LrFunctionContext"
local LrTasks = import "LrTasks"
local LrFileUtils = import "LrFileUtils"
local LrPathUtils = import "LrPathUtils"

local Http = require "HTTP"
local Settings = require "Settings"

local logger = LrLogger("RyoreachAI-Export")
logger:enable("logfile")

local Export = {}

function Export.processRenderedPhotos(functionContext, exportContext, photo, outputPath)
    logger:info("Exporting photo: " .. tostring(photo:getRawData("fileName")))

    local settings = Settings.load()
    local addMetadata = settings.add_ai_metadata or false
    local generateCaption = settings.auto_caption_on_export or false

    if generateCaption or addMetadata then
        local photoId = tostring(photo:getId())
        local captionResult = Http.generateCaption(photoId)

        if captionResult and captionResult.content then
            local outputFile = io.open(outputPath, "a")
            if outputFile then
                outputFile:close()
            end
            logger:info("Caption generated for exported photo: " .. photoId)
        end
    end

    return true
end

function Export.processRenderedPhotosFilter(functionContext, exportContext, photos, outputFiles)
    logger:info("Batch export of " .. #photos .. " photos")

    local processed = 0
    for i, photo in ipairs(photos) do
        local success = Export.processRenderedPhotos(
            functionContext, exportContext, photo, outputFiles[i]
        )
        if success then
            processed = processed + 1
        end
    end

    logger:info("Export completed: " .. processed .. "/" .. #photos)
    return true
end

function Export.getExportPreset()
    return {
        title = "Ryoreach AI Export",
        file = "Export.lua",
        allowFileType = true,
        allowMetadata = true,
        allowWatermark = true,
        allowOutputSharpening = true,
    }
end

return Export
