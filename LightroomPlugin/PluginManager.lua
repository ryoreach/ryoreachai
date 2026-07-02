--[[
PluginManager.lua: Core plugin logic and event handling
]]

local LrDialogs = import "LrDialogs"
local LrLogger = import "LrLogger"
local LrProgressScope = import "LrProgressScope"
local LrFunctionContext = import "LrFunctionContext"
local LrApplication = import "LrApplication"
local LrSelection = import "LrSelection"
local LrTasks = import "LrTasks"
local LrFileUtils = import "LrFileUtils"
local LrPathUtils = import "LrPathUtils"

local Http = require "HTTP"
local Settings = require "Settings"

local logger = LrLogger("RyoreachAI-Manager")
logger:enable("logfile")
logger:info("PluginManager initialized")

local PluginManager = {}

function PluginManager.initialize()
    local settings = Settings.load()
    local backendUrl = Settings.getBackendUrl()
    Http.setBaseUrl(backendUrl)

    logger:info("Plugin initialized with backend: " .. backendUrl)
    return true
end

function PluginManager.getSelectedPhotos()
    local catalog = LrApplication.activeCatalog()
    local photos = catalog:getTargetPhotos()

    if not photos or #photos == 0 then
        photos = LrSelection.selectedPhotos()
    end

    if not photos or #photos == 0 then
        LrDialogs.message("Ryoreach AI", "Please select at least one photo first.")
        return nil
    end

    return photos
end

function PluginManager.getPhotoId(photo)
    if not photo then
        return nil
    end
    return photo:getId()
end

function PluginManager.getPhotoPath(photo)
    if not photo then
        return nil
    end
    return photo:getRawData("path")
end

function PluginManager.autoEditSelected(progress)
    local photos = PluginManager.getSelectedPhotos()
    if not photos then
        return
    end

    local total = #photos
    LrFunctionContext.callWithContext("autoEdit", function(context)
        local progressScope = LrProgressScope(context, "Ryoreach AI Auto Edit")
        progressScope:setPortion("ofTotal", total)

        for i, photo in ipairs(photos) do
            if progressScope:isCanceled() then
                break
            end

            progressScope:setCaption("Analyzing photo " .. i .. " of " .. total)
            progressScope:setProgress(i / total)

            local photoId = PluginManager.getPhotoId(photo)
            local result = Http.autoEdit(photoId)

            if result then
                logger:info("Auto edit completed for photo " .. photoId)
            else
                logger:warning("Auto edit failed for photo " .. photoId)
            end

            LrTasks.sleep(100)
        end

        progressScope:done()
        LrDialogs.showBezel("Ryoreach AI: Auto edit completed for " .. total .. " photos")
    end)
end

function PluginManager.oneClickEnhanceSelected(progress)
    local photos = PluginManager.getSelectedPhotos()
    if not photos then
        return
    end

    LrFunctionContext.callWithContext("oneClickEnhance", function(context)
        local progressScope = LrProgressScope(context, "Ryoreach AI One-Click Enhance")
        progressScope:setPortion("ofTotal", #photos)

        for i, photo in ipairs(photos) do
            if progressScope:isCanceled() then
                break
            end

            progressScope:setCaption("Enhancing photo " .. i .. " of " .. #photos)
            progressScope:setProgress(i / #photos)

            local photoId = PluginManager.getPhotoId(photo)
            Http.oneClickEnhance(photoId)

            LrTasks.sleep(50)
        end

        progressScope:done()
        LrDialogs.showBezel("Ryoreach AI: One-click enhancement completed")
    end)
end

function PluginManager.detectScenesForSelected()
    local photos = PluginManager.getSelectedPhotos()
    if not photos then
        return
    end

    LrFunctionContext.callWithContext("detectScenes", function(context)
        local progressScope = LrProgressScope(context, "Ryoreach AI Scene Detection")
        progressScope:setPortion("ofTotal", #photos)

        local results = {}
        for i, photo in ipairs(photos) do
            if progressScope:isCanceled() then
                break
            end

            progressScope:setCaption("Analyzing photo " .. i .. " of " .. #photos)
            progressScope:setProgress(i / #photos)

            local photoId = PluginManager.getPhotoId(photo)
            local result = Http.detectScene(photoId)

            if result then
                table.insert(results, {
                    photo = photo,
                    scenes = result.scenes,
                    primary = result.primary_scene,
                })
            end

            LrTasks.sleep(50)
        end

        progressScope:done()

        if #results > 0 then
            PluginManager.showDetectionResults(results)
        end
    end)
end

function PluginManager.showDetectionResults(results)
    local message = "Scene Detection Results:\n\n"
    for _, r in ipairs(results) do
        local photoName = r.photo:getRawData("fileName") or "Unknown"
        message = message .. photoName .. ": " .. (r.primary or "unknown") .. "\n"
    end
    LrDialogs.message("Ryoreach AI Detection", message)
end

function PluginManager.generateCaptionsForSelected()
    local photos = PluginManager.getSelectedPhotos()
    if not photos then
        return
    end

    LrFunctionContext.callWithContext("generateCaptions", function(context)
        local progressScope = LrProgressScope(context, "Ryoreach AI Caption Generation")
        progressScope:setPortion("ofTotal", #photos)

        for i, photo in ipairs(photos) do
            if progressScope:isCanceled() then
                break
            end

            progressScope:setCaption("Generating caption " .. i .. " of " .. #photos)
            progressScope:setProgress(i / #photos)

            local photoId = PluginManager.getPhotoId(photo)
            Http.generateCaption(photoId)

            LrTasks.sleep(100)
        end

        progressScope:done()
        LrDialogs.showBezel("Ryoreach AI: Captions generated")
    end)
end

function PluginManager.analyzeCulling()
    local photos = PluginManager.getSelectedPhotos()
    if not photos then
        return
    end

    LrFunctionContext.callWithContext("culling", function(context)
        local progressScope = LrProgressScope(context, "Ryoreach AI Photo Culling")
        progressScope:setPortion("ofTotal", #photos)

        local results = {}
        for i, photo in ipairs(photos) do
            if progressScope:isCanceled() then
                break
            end

            progressScope:setCaption("Analyzing photo " .. i .. " of " .. #photos)
            progressScope:setProgress(i / #photos)

            local photoId = PluginManager.getPhotoId(photo)
            local result = Http.analyzePhoto(photoId)

            if result then
                table.insert(results, {
                    photo = photo,
                    overall_score = result.overall_score,
                    is_blurry = result.is_blurry,
                    suggested_rating = result.suggested_rating,
                    should_reject = result.should_reject,
                    should_flag = result.should_flag,
                })
            end

            LrTasks.sleep(50)
        end

        progressScope:done()
        PluginManager.showCullingResults(results)
    end)
end

function PluginManager.showCullingResults(results)
    -- Sort by overall score descending
    table.sort(results, function(a, b)
        return a.overall_score > b.overall_score
    end)

    local flagged = 0
    local rejected = 0
    local total = #results

    for _, r in ipairs(results) do
        if r.should_flag then
            flagged = flagged + 1
        end
        if r.should_reject then
            rejected = rejected + 1
        end
    end

    local summary = "Culling Results:\n\n"
    summary = summary .. "Total photos: " .. total .. "\n"
    summary = summary .. "Flag as good: " .. flagged .. "\n"
    summary = summary .. "Reject as bad: " .. rejected .. "\n\n"

    summary = summary .. "Top picks:\n"
    local topCount = math.min(3, total)
    for i = 1, topCount do
        local r = results[i]
        local name = r.photo:getRawData("fileName") or "Unknown"
        summary = summary .. (i) .. ". " .. name
        summary = summary .. " (Score: " .. string.format("%.2f", r.overall_score) .. ")\n"
    end

    LrDialogs.message("Ryoreach AI Culling", summary)
end

function PluginManager.specializedEnhance(style)
    local photos = PluginManager.getSelectedPhotos()
    if not photos then
        return
    end

    LrFunctionContext.callWithContext("specializedEnhance", function(context)
        local progressScope = LrProgressScope(context, "Ryoreach AI " .. style .. " Enhancement")
        progressScope:setPortion("ofTotal", #photos)

        for i, photo in ipairs(photos) do
            if progressScope:isCanceled() then
                break
            end

            progressScope:setCaption("Applying " .. style .. " enhancement to " .. i .. " of " .. #photos)
            progressScope:setProgress(i / #photos)

            local photoId = PluginManager.getPhotoId(photo)
            Http.specializedEnhance(photoId, style)

            LrTasks.sleep(50)
        end

        progressScope:done()
        LrDialogs.showBezel("Ryoreach AI: " .. style .. " enhancement applied")
    end)
end

function PluginManager.generateKeywords()
    local photos = PluginManager.getSelectedPhotos()
    if not photos then
        return
    end

    LrFunctionContext.callWithContext("keywords", function(context)
        local progressScope = LrProgressScope(context, "Ryoreach AI Keyword Generation")
        progressScope:setPortion("ofTotal", #photos)

        for i, photo in ipairs(photos) do
            if progressScope:isCanceled() then
                break
            end

            progressScope:setCaption("Generating keywords " .. i .. " of " .. #photos)
            progressScope:setProgress(i / #photos)

            local photoId = PluginManager.getPhotoId(photo)
            Http.generateKeywords(photoId)

            LrTasks.sleep(100)
        end

        progressScope:done()
        LrDialogs.showBezel("Ryoreach AI: Keywords generated")
    end)
end

function PluginManager.searchPhotos(query)
    if not query or #query == 0 then
        LrDialogs.message("Ryoreach AI", "Please enter a search query.")
        return
    end

    LrFunctionContext.callWithContext("search", function(context)
        local progressScope = LrProgressScope(context, "Ryoreach AI Search")
        progressScope:setCaption("Searching for: " .. query)

        local result = Http.searchPhotos(query)
        progressScope:done()

        if result and result.photos then
            LrDialogs.message("Ryoreach AI Search",
                "Found " .. result.total .. " photos matching: \"" .. query .. "\"")
        end
    end)
end

function PluginManager.checkBackendConnection()
    local connected = Http.ping()
    if connected then
        LrDialogs.showBezel("Ryoreach AI: Backend connected")
    else
        LrDialogs.message("Ryoreach AI",
            "Cannot connect to the Ryoreach AI backend.\n\n" ..
            "Please start the backend server on:\n" ..
            Settings.getBackendUrl())
    end
    return connected
end

function PluginManager.getLicenseInfo()
    local result = Http.getLicenseStatus()
    if result then
        LrDialogs.message("Ryoreach AI License",
            "Tier: " .. (result.tier or "Free") .. "\n" ..
            "Valid: " .. tostring(result.valid) .. "\n\n" ..
            "Features:\n" ..
            "- AI Auto Edit: " .. tostring(result.features and result.features.ai_auto_edit or false) .. "\n" ..
            "- Scene Detection: " .. tostring(result.features and result.features.scene_detection or false) .. "\n" ..
            "- AI Masking: " .. tostring(result.features and result.features.ai_masking or false) .. "\n" ..
            "- Generative AI: " .. tostring(result.features and result.features.generative_ai or false) .. "\n" ..
            "- Photo Culling: " .. tostring(result.features and result.features.photo_culling or false) .. "\n" ..
            "- Batch Processing: " .. tostring(result.features and result.features.batch_processing or false))
    else
        LrDialogs.message("Ryoreach AI", "Unable to fetch license information.")
    end
end

return PluginManager
