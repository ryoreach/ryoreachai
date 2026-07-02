--[[
Ryoreach AI - Adobe Lightroom Classic Plugin
Info.lua: Plugin registration and metadata
]]

return {
    LrSdkVersion = 8.0,
    LrToolkitIdentifier = "com.ryoreachai.lightroom.plugin",
    LrPluginName = "Ryoreach AI",
    LrPluginDescription = "AI-Powered Photo Editing Assistant for Adobe Lightroom Classic",
    LrPluginVersion = "1.0.0",
    LrPluginInfoUrl = "https://ryoreachai.com",
    LrPluginInfoProvider = "Ryoreach AI Team",

    LrLibraryMenuItems = {
        {
            title = "Ryoreach AI Panel",
            file = "UI.lua",
        },
    },

    LrDevelopMenuItems = {
        {
            title = "AI Auto Edit",
            file = "PluginManager.lua",
        },
    },

    VERSION = {
        major = 1,
        minor = 0,
        patch = 0,
        build = 1,
    },
}
