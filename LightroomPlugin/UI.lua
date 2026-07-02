--[[
UI.lua: Modern Adobe-style UI for Ryoreach AI Lightroom plugin
]]

local LrView = import "LrView"
local LrDialogs = import "LrDialogs"
local LrLogger = import "LrLogger"
local LrProgressScope = import "LrProgressScope"
local LrFunctionContext = import "LrFunctionContext"
local LrTasks = import "LrTasks"
local LrApplication = import "LrApplication"
local LrSelection = import "LrSelection"
local LrBinding = import "LrBinding"

local Http = require "HTTP"
local Settings = require "Settings"
local PluginManager = require "PluginManager"

local logger = LrLogger("RyoreachAI-UI")
logger:enable("logfile")

local UI = {}

function UI.startDialog(propertyTable)
    logger:info("Ryoreach AI panel opened")

    local settings = Settings.load()
    local f = LrView.osFactory()
    local bind = LrBinding.bind
    local observeProperty = LrBinding.observeProperty

    propertyTable.settingsVisible = false
    propertyTable.licenseVisible = false
    propertyTable.searchQuery = ""
    propertyTable.backendStatus = "Checking..."
    propertyTable.selectedStyle = "portrait"
    propertyTable.selectedMaskType = "sky"
    propertyTable.selectedEnhancement = "auto"

    local styles = {
        { title = "Portrait", value = "portrait" },
        { title = "Landscape", value = "landscape" },
        { title = "Wedding", value = "wedding" },
        { title = "Wildlife", value = "wildlife" },
        { title = "Product", value = "product" },
        { title = "Night", value = "night" },
        { title = "Street", value = "street" },
        { title = "Travel", value = "travel" },
        { title = "Food", value = "food" },
        { title = "Sports", value = "sports" },
        { title = "Architecture", value = "architecture" },
        { title = "Macro", value = "macro" },
    }

    local maskTypes = {
        { title = "Sky", value = "sky" },
        { title = "People", value = "people" },
        { title = "Face", value = "face" },
        { title = "Background", value = "background" },
        { title = "Foreground", value = "foreground" },
        { title = "Ocean", value = "ocean" },
        { title = "Building", value = "building" },
        { title = "Tree", value = "tree" },
        { title = "Shadow", value = "shadow" },
        { title = "Highlight", value = "highlight" },
    }

    -- Build the UI
    local contents = f:column {
        spacing = 8,
        fill_width = true,
        fill_height = true,

        -- Header
        f:row {
            spacing = 6,
            fill_width = true,
            alignment = "center",
            border_bottom = 1,
            padding_bottom = 8,

            f:static_text {
                title = "Ryoreach AI",
                font = "<systemBold>",
                size = "systemFontSize",
                alignment = "center",
            },

            f:push_button {
                title = "Settings",
                width = 24,
                height = 24,
                action = function()
                    propertyTable.settingsVisible = not propertyTable.settingsVisible
                end,
            },
        },

        -- Connection Status
        f:row {
            spacing = 4,
            fill_width = true,
            visible = bind("settingsVisible"),

            f:static_text {
                title = "Backend:",
                width = 60,
            },
            f:static_text {
                title = bind("backendStatus"),
                width = 100,
            },
            f:push_button {
                title = "Check",
                action = function()
                    local connected = Http.ping()
                    propertyTable.backendStatus = connected and "Connected" or "Disconnected"
                end,
            },
            f:push_button {
                title = "Settings",
                action = function()
                    Settings.load()
                    LrDialogs.message("Ryoreach AI Settings",
                        "Backend: " .. Settings.getBackendUrl() .. "\n" ..
                        "Theme: " .. Settings.get("theme") .. "\n" ..
                        "Auto Edit: " .. tostring(Settings.get("ai_auto_edit")) .. "\n" ..
                        "Scene Detection: " .. tostring(Settings.get("ai_scene_detection")) .. "\n" ..
                        "Batch Size: " .. Settings.get("batch_size"))
                end,
            },
            f:push_button {
                title = "License",
                action = function()
                    PluginManager.getLicenseInfo()
                end,
            },
        },

        -- Separator
        f:separator { fill_width = true },

        -- Main Action Buttons
        f:group_box {
            title = "AI Quick Actions",
            fill_width = true,
            spacing = 6,
            margin = 8,

            f:column {
                spacing = 4,
                fill_width = true,

                f:push_button {
                    title = "AI Auto Edit",
                    width = 260,
                    height = 28,
                    action = function()
                        PluginManager.autoEditSelected()
                    end,
                },

                f:push_button {
                    title = "One-Click Enhancement",
                    width = 260,
                    height = 28,
                    action = function()
                        PluginManager.oneClickEnhanceSelected()
                    end,
                },

                f:row {
                    spacing = 4,
                    fill_width = true,

                    f:push_button {
                        title = "Detect Scenes",
                        width = 125,
                        height = 28,
                        action = function()
                            PluginManager.detectScenesForSelected()
                        end,
                    },

                    f:push_button {
                        title = "Photo Culling",
                        width = 125,
                        height = 28,
                        action = function()
                            PluginManager.analyzeCulling()
                        end,
                    },
                },
            },
        },

        -- Specialized Enhancement
        f:group_box {
            title = "Specialized Enhancement",
            fill_width = true,
            spacing = 6,
            margin = 8,

            f:column {
                spacing = 4,
                fill_width = true,

                f:popup_menu {
                    items = styles,
                    value = bind("selectedStyle"),
                    width = 260,
                },

                f:push_button {
                    title = "Apply Enhancement",
                    width = 260,
                    height = 28,
                    action = function()
                        PluginManager.specializedEnhance(propertyTable.selectedStyle)
                    end,
                },
            },
        },

        -- AI Masking
        f:group_box {
            title = "AI Masking",
            fill_width = true,
            spacing = 6,
            margin = 8,

            f:column {
                spacing = 4,
                fill_width = true,

                f:popup_menu {
                    items = maskTypes,
                    value = bind("selectedMaskType"),
                    width = 260,
                },

                f:push_button {
                    title = "Generate Mask",
                    width = 260,
                    height = 28,
                    action = function()
                        local photos = PluginManager.getSelectedPhotos()
                        if photos then
                            for _, photo in ipairs(photos) do
                                local photoId = PluginManager.getPhotoId(photo)
                                Http.generateMasks(photoId, { propertyTable.selectedMaskType })
                            end
                            LrDialogs.showBezel("Ryoreach AI: Mask generated")
                        end
                    end,
                },
            },
        },

        -- Generative AI
        f:group_box {
            title = "Generative AI",
            fill_width = true,
            spacing = 6,
            margin = 8,

            f:column {
                spacing = 4,
                fill_width = true,

                f:push_button {
                    title = "Generate Captions",
                    width = 260,
                    height = 28,
                    action = function()
                        PluginManager.generateCaptionsForSelected()
                    end,
                },

                f:push_button {
                    title = "Generate Keywords",
                    width = 260,
                    height = 28,
                    action = function()
                        PluginManager.generateKeywords()
                    end,
                },

                f:push_button {
                    title = "Instagram Captions",
                    width = 260,
                    height = 28,
                    action = function()
                        local photos = PluginManager.getSelectedPhotos()
                        if photos then
                            local photoId = PluginManager.getPhotoId(photos[1])
                            local result = Http.generateInstagramCaption(photoId)
                            if result and result.content then
                                LrDialogs.message("Instagram Caption", result.content)
                            end
                        end
                    end,
                },
            },
        },

        -- Search
        f:group_box {
            title = "Natural Language Search",
            fill_width = true,
            spacing = 6,
            margin = 8,

            f:column {
                spacing = 4,
                fill_width = true,

                f:edit_field {
                    value = bind("searchQuery"),
                    width = 260,
                    placeholder = "e.g., Show me sunset photos...",
                },

                f:push_button {
                    title = "Search",
                    width = 260,
                    height = 28,
                    action = function()
                        PluginManager.searchPhotos(propertyTable.searchQuery)
                    end,
                },
            },
        },

        -- Batch Processing
        f:group_box {
            title = "Batch Processing",
            fill_width = true,
            spacing = 6,
            margin = 8,

            f:column {
                spacing = 4,
                fill_width = true,

                f:push_button {
                    title = "Batch Edit Selected",
                    width = 260,
                    height = 28,
                    action = function()
                        local photos = PluginManager.getSelectedPhotos()
                        if photos then
                            local photoIds = {}
                            for _, photo in ipairs(photos) do
                                table.insert(photoIds, PluginManager.getPhotoId(photo))
                            end
                            local result = Http.batchEdit(photoIds, {
                                exposure = 0.2,
                                contrast = 10,
                            })
                            if result then
                                LrDialogs.showBezel("Ryoreach AI: Batch edit started")
                            end
                        end
                    end,
                },

                f:push_button {
                    title = "Generate All Captions",
                    width = 260,
                    height = 28,
                    action = function()
                        PluginManager.generateCaptionsForSelected()
                    end,
                },

                f:push_button {
                    title = "Generate All Keywords",
                    width = 260,
                    height = 28,
                    action = function()
                        PluginManager.generateKeywords()
                    end,
                },
            },
        },
    }

    -- Check backend connection on startup
    LrTasks.startAsyncTask(function()
        local connected = Http.ping()
        propertyTable.backendStatus = connected and "Connected" or "Disconnected"
    end)

    return contents
end

function UI.sectionsForTopLevelDialog(viewFactory, propertyTable)
    propertyTable.sectionVisible = true

    return {
        {
            title = "Ryoreach AI",
            syncId = "ryoreachai_panel",
            view = UI.startDialog(propertyTable),
        },
    }
end

return UI
