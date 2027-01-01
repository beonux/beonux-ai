.pragma library

// "Open Files": which app a person means. Only an app that is installed is ever named, and a person opens it.

const ORDER = /^(?:please |can you |could you |peux-tu |pouvez-vous )?(?:open|start|launch|run|ouvre|ouvrez|ouvrir|lance|lancez|lancer|démarre|démarrez|démarrer)\s+(.+)$/;
const BEFORE = /^(?:the |my |app |application |le |la |les |l'|mon |ma |mes |l'app |l'application )+/;
const AFTER = /(?: app| application|,? please|,? s'il (?:te|vous) plaît|\s*[.!?])+$/;
const MOST = 3;

// The words as they are compared: small letters, one kind of apostrophe, one space.
function plain(text) {
    return String(text ?? "").toLowerCase().replace(/[’`]/g, "'").replace(/\s+/g, " ").trim();
}

// The name in "please open the Files app", or nothing.
function nameIn(query) {
    const order = plain(query).match(ORDER);
    return order ? order[1].replace(AFTER, "").replace(BEFORE, "").trim() : "";
}

// How well this app fits: 0 for its whole name, more for less, and -1 for not at all.
function distance(app, wanted) {
    const name = plain(app.name);
    const other = plain(app.genericName);
    const words = name.split(/[ -]/);
    const ways = [name === wanted, other === wanted, name.startsWith(wanted), words.some(word => word.startsWith(wanted))];
    return ways.indexOf(true);
}

// The apps that fit, the best first. One letter names no app.
function apps(query, installed) {
    const wanted = nameIn(query);
    if (wanted.length < 2)
        return [];
    const fits = installed.filter(app => app && !app.noDisplay).map(app => ({ app, far: distance(app, wanted) })).filter(one => one.far >= 0);
    fits.sort((a, b) => a.far - b.far || plain(a.app.name).localeCompare(plain(b.app.name)));
    // Whoever says the whole name means this one app.
    const exact = fits.filter(one => one.far === 0);
    return (exact.length ? exact : fits).slice(0, MOST).map(one => one.app);
}

// What the launcher says above its rows. "I do not know" is left out when a row below it does what the person asked for.
function told(answer, source, found) {
    return source === "none" && found.length ? "" : answer;
}
