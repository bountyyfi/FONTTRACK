/**
 * FontMirror Dashboard - WebSocket client
 *
 * Connects to the FontMirror backend and displays intercepted
 * Google Fonts requests in real-time, reconstructing browsing history.
 */

(function () {
    "use strict";

    // State
    const state = {
        entries: [],
        uniqueDomains: new Set(),
        uniquePages: new Set(),
        domainCounts: {},
        startTime: null,
        durationInterval: null,
    };

    // DOM references
    const els = {
        liveIndicator: document.getElementById("live-indicator"),
        liveText: document.getElementById("live-text"),
        entryCount: document.getElementById("entry-count"),
        historyList: document.getElementById("history-list"),
        emptyState: document.getElementById("empty-state"),
        statSites: document.getElementById("stat-sites"),
        statPages: document.getElementById("stat-pages"),
        statRequests: document.getElementById("stat-requests"),
        statDuration: document.getElementById("stat-duration"),
        domainBars: document.getElementById("domain-bars"),
        rawRequest: document.getElementById("raw-request"),
    };

    // WebSocket connection
    let ws = null;
    let reconnectDelay = 1000;

    function connect() {
        const protocol = location.protocol === "https:" ? "wss:" : "ws:";
        ws = new WebSocket(protocol + "//" + location.host + "/ws");

        ws.onopen = function () {
            reconnectDelay = 1000;
            els.liveIndicator.className = "live-indicator online";
            els.liveText.textContent = "LIVE";
        };

        ws.onclose = function () {
            els.liveIndicator.className = "live-indicator offline";
            els.liveText.textContent = "DISCONNECTED";
            setTimeout(connect, reconnectDelay);
            reconnectDelay = Math.min(reconnectDelay * 2, 10000);
        };

        ws.onerror = function () {
            ws.close();
        };

        ws.onmessage = function (event) {
            try {
                var entry = JSON.parse(event.data);
                processEntry(entry);
            } catch (e) {
                console.error("Failed to parse message:", e);
            }
        };
    }

    function processEntry(entry) {
        state.entries.push(entry);

        if (!state.startTime) {
            state.startTime = new Date();
            startDurationTimer();
        }

        // Track unique domains and pages
        if (entry.domain && entry.domain !== "unknown") {
            state.uniqueDomains.add(entry.domain);
        }
        if (entry.referer && entry.referer !== "unknown") {
            state.uniquePages.add(entry.referer);
        }

        // Track domain counts
        var domain = entry.domain || "unknown";
        state.domainCounts[domain] = (state.domainCounts[domain] || 0) + 1;

        addToTimeline(entry);
        updateStats();
        updateRawView(entry);
        updateDomainBars();
    }

    function addToTimeline(entry) {
        // Remove empty state on first entry
        if (els.emptyState) {
            els.emptyState.remove();
        }

        var div = document.createElement("div");
        div.className = "history-entry new-entry";

        var time = formatTime(entry.timestamp);
        var domain = escapeHtml(entry.domain || "unknown");
        var path = escapeHtml(entry.page_path || "/");
        var font = escapeHtml(entry.font_family || "unknown");

        div.innerHTML =
            '<div class="entry-time">' + time + "</div>" +
            '<div class="entry-content">' +
                '<div class="entry-domain">' + domain + "</div>" +
                '<div class="entry-path">' + path + "</div>" +
                '<div class="entry-font">Font: <span>' + font + "</span></div>" +
            "</div>";

        // Insert at top
        els.historyList.insertBefore(div, els.historyList.firstChild);

        // Remove green highlight after animation
        setTimeout(function () {
            div.classList.remove("new-entry");
        }, 2000);

        // Update entry count
        els.entryCount.textContent = state.entries.length + " entries";

        // Limit DOM entries to prevent memory issues
        while (els.historyList.children.length > 500) {
            els.historyList.removeChild(els.historyList.lastChild);
        }
    }

    function updateStats() {
        els.statSites.textContent = state.uniqueDomains.size;
        els.statPages.textContent = state.uniquePages.size;
        els.statRequests.textContent = state.entries.length;
    }

    function startDurationTimer() {
        if (state.durationInterval) return;
        state.durationInterval = setInterval(function () {
            if (!state.startTime) return;
            var elapsed = Math.floor((Date.now() - state.startTime.getTime()) / 1000);
            var minutes = Math.floor(elapsed / 60);
            var seconds = elapsed % 60;
            if (minutes > 0) {
                els.statDuration.textContent = minutes + "m " + seconds + "s";
            } else {
                els.statDuration.textContent = seconds + "s";
            }
        }, 1000);
    }

    function updateRawView(entry) {
        var fontPath = "/css2?family=Roboto";
        try {
            var url = new URL(entry.font_url || "");
            fontPath = url.pathname + url.search;
        } catch (e) {
            // use default
        }

        var referer = entry.referer || "unknown";
        var ua = entry.user_agent || "unknown";
        // Truncate long user agents for display
        if (ua.length > 80) {
            ua = ua.substring(0, 77) + "...";
        }

        var html =
            '<span class="raw-line-method">GET ' + escapeHtml(fontPath) + " HTTP/2</span>\n" +
            '<span class="raw-line-host">Host: fonts.googleapis.com</span>\n' +
            '<span class="raw-line-referer">Referer: ' + escapeHtml(referer) + "</span>\n" +
            '<span class="raw-line-ua">User-Agent: ' + escapeHtml(ua) + "</span>";

        els.rawRequest.innerHTML = html;
    }

    function updateDomainBars() {
        var sorted = Object.entries(state.domainCounts)
            .sort(function (a, b) { return b[1] - a[1]; })
            .slice(0, 6);

        if (sorted.length === 0) return;

        var maxCount = sorted[0][1];
        var html = "";

        for (var i = 0; i < sorted.length; i++) {
            var domain = sorted[i][0];
            var count = sorted[i][1];
            var pct = Math.round((count / maxCount) * 100);

            html +=
                '<div class="domain-bar">' +
                    '<span class="domain-bar-name">' + escapeHtml(domain) + "</span>" +
                    '<div class="domain-bar-fill">' +
                        '<div class="domain-bar-fill-inner" style="width: ' + pct + '%"></div>' +
                    "</div>" +
                    '<span class="domain-bar-count">' + count + "</span>" +
                "</div>";
        }

        els.domainBars.innerHTML = html;
    }

    // Utility functions
    function formatTime(timestamp) {
        try {
            var d = new Date(timestamp);
            var h = d.getHours().toString().padStart(2, "0");
            var m = d.getMinutes().toString().padStart(2, "0");
            var s = d.getSeconds().toString().padStart(2, "0");
            return h + ":" + m + ":" + s;
        } catch (e) {
            return "--:--:--";
        }
    }

    function escapeHtml(str) {
        var div = document.createElement("div");
        div.appendChild(document.createTextNode(str));
        return div.innerHTML;
    }

    // Start
    connect();
})();
