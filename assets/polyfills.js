/* IE11 compatibility helpers and shared DOM utilities. ES5 only. */
(function () {
  "use strict";

  if (window.NodeList && !NodeList.prototype.forEach) {
    NodeList.prototype.forEach = Array.prototype.forEach;
  }
  if (window.Element) {
    if (!Element.prototype.matches) {
      Element.prototype.matches = Element.prototype.msMatchesSelector ||
        Element.prototype.webkitMatchesSelector;
    }
    if (!Element.prototype.closest) {
      Element.prototype.closest = function (selector) {
        var el = this;
        while (el && el.nodeType === 1) {
          if (el.matches(selector)) return el;
          el = el.parentElement || el.parentNode;
        }
        return null;
      };
    }
  }

  function hasClass(el, name) {
    if (!el) return false;
    return (" " + el.className + " ").indexOf(" " + name + " ") >= 0;
  }

  function addClass(el, name) {
    if (!el || hasClass(el, name)) return;
    el.className = el.className ? el.className + " " + name : name;
  }

  function removeClass(el, name) {
    if (!el) return;
    var re = new RegExp("(^|\\s)" + name + "(?=\\s|$)", "g");
    el.className = (" " + el.className + " ").replace(re, " ").replace(/^\s+|\s+$/g, "");
  }

  function toggleClass(el, name, force) {
    if (!el) return false;
    var on = (force === undefined || force === null) ? !hasClass(el, name) : !!force;
    if (on) addClass(el, name); else removeClass(el, name);
    return on;
  }

  function decodeQueryPart(text) {
    try {
      return decodeURIComponent(text.replace(/\+/g, " "));
    } catch (e) {
      return text;
    }
  }

  function queryPairs() {
    var query = window.location.search.replace(/^\?/, "");
    var raw = query ? query.split("&") : [];
    var out = [];
    for (var i = 0; i < raw.length; i++) {
      var part = raw[i];
      if (!part) continue;
      var eq = part.indexOf("=");
      var key = decodeQueryPart(eq >= 0 ? part.slice(0, eq) : part);
      var value = eq >= 0 ? decodeQueryPart(part.slice(eq + 1)) : "";
      out.push({ key: key, value: value, raw: part });
    }
    return out;
  }

  function getParam(name) {
    var pairs = queryPairs();
    for (var i = 0; i < pairs.length; i++) {
      if (pairs[i].key === name) return pairs[i].value;
    }
    return null;
  }

  /* values: { key: value } ; null/undefined/"" removes the parameter. */
  function updateQuery(values) {
    var pairs = queryPairs();
    var out = [];
    var keys = [];
    var k;
    for (k in values) {
      if (Object.prototype.hasOwnProperty.call(values, k)) keys.push(k);
    }
    for (var i = 0; i < pairs.length; i++) {
      var p = pairs[i];
      var seen = false;
      for (var j = 0; j < keys.length; j++) {
        if (keys[j] === p.key) {
          seen = true;
          var v = values[p.key];
          if (v !== null && v !== undefined && v !== "") {
            out.push(encodeURIComponent(p.key) + "=" + encodeURIComponent(String(v)));
          }
          break;
        }
      }
      if (!seen) out.push(p.raw);
    }
    for (var n = 0; n < keys.length; n++) {
      var name = keys[n];
      var target = values[name];
      var existed = false;
      for (var m = 0; m < pairs.length; m++) {
        if (pairs[m].key === name) { existed = true; break; }
      }
      if (!existed && target !== null && target !== undefined && target !== "") {
        out.push(encodeURIComponent(name) + "=" + encodeURIComponent(String(target)));
      }
    }
    var url = window.location.pathname + (out.length ? "?" + out.join("&") : "") +
      window.location.hash;
    try {
      window.history.replaceState(null, "", url);
    } catch (e) { /* file:// or old policy: the page keeps working without URL sync */ }
  }

  function keyName(event) {
    if (event.key) {
      // IE11/old Edge use legacy names ("Esc", "Up", "Down", ...).
      if (event.key === "Esc") return "Escape";
      if (event.key === "Up") return "ArrowUp";
      if (event.key === "Down") return "ArrowDown";
      if (event.key === "Left") return "ArrowLeft";
      if (event.key === "Right") return "ArrowRight";
      return event.key;
    }
    var code = event.keyCode || event.which;
    if (code === 27) return "Escape";
    if (code === 38) return "ArrowUp";
    if (code === 40) return "ArrowDown";
    if (code === 13) return "Enter";
    if (code === 191 || code === 111) return event.shiftKey ? "?" : "/";
    return "";
  }

  function scrollIntoViewTop(el) {
    if (!el) return;
    try { el.scrollIntoView(true); } catch (e) {
      try { el.scrollIntoView(); } catch (e2) {}
    }
  }

  window.PredelyLegacy = {
    hasClass: hasClass,
    addClass: addClass,
    removeClass: removeClass,
    toggleClass: toggleClass,
    getParam: getParam,
    updateQuery: updateQuery,
    keyName: keyName,
    scrollIntoViewTop: scrollIntoViewTop
  };
})();
