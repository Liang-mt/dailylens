// DailyLens Browser Bridge - Service Worker (增强版)
// 监听 tab 更新事件，将 URL、标题、页面元数据 POST 到本地 Flask 服务

const API_URL = "http://127.0.0.1:51827/api/v1/browser-event";

// 去重：记录最近发送的 URL，避免短时间内重复发送
const recentUrls = new Map(); // url -> timestamp
const DEBOUNCE_MS = 5000;

function shouldSend(url) {
    if (!url || url.startsWith("chrome://") || url.startsWith("about:") || url.startsWith("edge://")) {
        return false;
    }
    const lastSent = recentUrls.get(url);
    if (lastSent && Date.now() - lastSent < DEBOUNCE_MS) {
        return false;
    }
    return true;
}

// 从 URL 提取网站信息
function extractSiteInfo(url) {
    try {
        const u = new URL(url);
        const hostname = u.hostname.replace(/^www\./, "");

        // 已知网站分类
        const siteMap = {
            "bilibili.com": { name: "哔哩哔哩", category: "娱乐", platform: "bilibili" },
            "youtube.com": { name: "YouTube", category: "娱乐", platform: "youtube" },
            "github.com": { name: "GitHub", category: "工作", platform: "github" },
            "gitlab.com": { name: "GitLab", category: "工作", platform: "gitlab" },
            "stackoverflow.com": { name: "Stack Overflow", category: "学习", platform: "stackoverflow" },
            "juejin.cn": { name: "掘金", category: "学习", platform: "juejin" },
            "csdn.net": { name: "CSDN", category: "学习", platform: "csdn" },
            "zhihu.com": { name: "知乎", category: "学习", platform: "zhihu" },
            "jianshu.com": { name: "简书", category: "学习", platform: "jianshu" },
            "medium.com": { name: "Medium", category: "学习", platform: "medium" },
            "docs.google.com": { name: "Google Docs", category: "工作", platform: "google_docs" },
            "notion.so": { name: "Notion", category: "工作", platform: "notion" },
            "feishu.cn": { name: "飞书", category: "工作", platform: "feishu" },
            "yuque.com": { name: "语雀", category: "工作", platform: "yuque" },
            "taobao.com": { name: "淘宝", category: "购物", platform: "taobao" },
            "jd.com": { name: "京东", category: "购物", platform: "jd" },
            "douyin.com": { name: "抖音", category: "娱乐", platform: "douyin" },
            "weibo.com": { name: "微博", category: "社交", platform: "weibo" },
            "twitter.com": { name: "Twitter", category: "社交", platform: "twitter" },
            "x.com": { name: "X", category: "社交", platform: "x" },
            "reddit.com": { name: "Reddit", category: "社交", platform: "reddit" },
            "v2ex.com": { name: "V2EX", category: "社交", platform: "v2ex" },
            "chat.openai.com": { name: "ChatGPT", category: "AI", platform: "chatgpt" },
            "chatgpt.com": { name: "ChatGPT", category: "AI", platform: "chatgpt" },
            "claude.ai": { name: "Claude", category: "AI", platform: "claude" },
            "kimi.moonshot.cn": { name: "Kimi", category: "AI", platform: "kimi" },
        };

        // 匹配域名
        for (const [domain, info] of Object.entries(siteMap)) {
            if (hostname === domain || hostname.endsWith("." + domain)) {
                return { ...info, hostname };
            }
        }

        return { name: hostname, category: "浏览", platform: hostname.replace(/\./g, "_"), hostname };
    } catch {
        return { name: "未知网站", category: "浏览", platform: "unknown", hostname: "" };
    }
}

// 推断用户行为
function inferAction(url, title) {
    const u = url.toLowerCase();
    const t = (title || "").toLowerCase();

    if (u.includes("/watch") || u.includes("/video") || u.includes("/play")) return "看视频";
    if (u.includes("/live") || u.includes("/stream")) return "看直播";
    if (t.includes("搜索") || t.includes("search") || t.includes("results")) return "搜索";
    if (u.includes("/article") || u.includes("/post") || u.includes("/blog") || u.includes("/docs")) return "读文章";
    if (u.includes("/login") || u.includes("/signin")) return "登录";
    if (t.includes("dashboard") || t.includes("控制台") || t.includes("面板")) return "查看面板";
    if (u.includes("/issues") || u.includes("/pull/") || u.includes("/merge_requests")) return "代码审查";
    if (u.includes("/commit") || u.includes("/tree/") || u.includes("/blob/")) return "查看代码";
    return "浏览网页";
}

// 尝试从页面提取更丰富的信息（通过 content script 注入）
async function getPageMetadata(tabId) {
    try {
        const results = await chrome.scripting.executeScript({
            target: { tabId },
            func: () => {
                const meta = {};

                // Open Graph 元数据
                const ogTitle = document.querySelector('meta[property="og:title"]');
                const ogDesc = document.querySelector('meta[property="og:description"]');
                const ogType = document.querySelector('meta[property="og:type"]');
                if (ogTitle) meta.og_title = ogTitle.content;
                if (ogDesc) meta.og_description = ogDesc.content;
                if (ogType) meta.og_type = ogType.content;

                // 页面 description
                const desc = document.querySelector('meta[name="description"]');
                if (desc) meta.description = desc.content;

                // B站特殊提取
                if (location.hostname.includes("bilibili.com")) {
                    const videoTitle = document.querySelector(".video-title, h1");
                    const upName = document.querySelector(".up-name, .username");
                    const danmakuCount = document.querySelector(".dm, .danmaku-count");
                    if (videoTitle) meta.video_title = videoTitle.textContent.trim();
                    if (upName) meta.up_name = upName.textContent.trim();
                    if (danmakuCount) meta.danmaku = danmakuCount.textContent.trim();
                }

                // YouTube 特殊提取
                if (location.hostname.includes("youtube.com")) {
                    const channelName = document.querySelector("#channel-name, ytd-channel-name");
                    const videoTitle = document.querySelector("h1.ytd-video-primary-info-renderer, h1.style-scope");
                    if (channelName) meta.channel = channelName.textContent.trim();
                    if (videoTitle) meta.video_title = videoTitle.textContent.trim();
                }

                // 通用：提取页面主标题
                const h1 = document.querySelector("h1");
                if (h1) meta.h1 = h1.textContent.trim().substring(0, 200);

                // 页面文本摘要（前 500 字符）
                const bodyText = document.body?.innerText?.substring(0, 500);
                if (bodyText) meta.text_preview = bodyText;

                return meta;
            }
        });

        return results?.[0]?.result || {};
    } catch (err) {
        // 某些页面不允许注入脚本（如 chrome:// 页面）
        return {};
    }
}

async function sendEvent(url, title, tabId) {
    if (!shouldSend(url)) return;

    const siteInfo = extractSiteInfo(url);
    const action = inferAction(url, title);

    // 尝试获取页面元数据
    let pageMetadata = {};
    if (tabId) {
        pageMetadata = await getPageMetadata(tabId);
    }

    try {
        const response = await fetch(API_URL, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                url: url,
                title: title || "",
                timestamp: new Date().toISOString(),
                site_name: siteInfo.name,
                site_category: siteInfo.category,
                platform: siteInfo.platform,
                action: action,
                page_metadata: pageMetadata,
            }),
        });

        if (response.ok) {
            recentUrls.set(url, Date.now());
            // 清理超过 1 分钟的旧记录
            for (const [k, v] of recentUrls) {
                if (Date.now() - v > 60000) recentUrls.delete(k);
            }
        }
    } catch (err) {
        // 本地服务未启动时静默失败
        console.debug("DailyLens: 无法连接到本地服务", err.message);
    }
}

// 监听 tab 更新（页面加载完成时触发）
chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
    if (changeInfo.status === "complete" && tab.url) {
        sendEvent(tab.url, tab.title, tabId);
    }
});

// 监听 tab 激活（切换 tab 时触发）
chrome.tabs.onActivated.addListener(async (activeInfo) => {
    try {
        const tab = await chrome.tabs.get(activeInfo.tabId);
        if (tab.url) {
            sendEvent(tab.url, tab.title, activeInfo.tabId);
        }
    } catch (err) {
        // tab 可能已关闭
    }
});
