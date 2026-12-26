// The replay uses recorded timestamps. The terrain and the vehicle are schematic.
window.PatoReplay = (() => {
  function track(rows, event) {
    const dated = rows
      .map(row => ({ row, stamp: Date.parse(row.observed_at_utc) }))
      .filter(point => Number.isFinite(point.stamp))
      .sort((a, b) => a.stamp - b.stamp);
    if (!dated.length) return null;
    const start = dated[0].stamp;
    const points = dated.map(({ row, stamp }) => ({ row, time: stamp - start, gap: false }));
    const intervals = points.slice(1).map((p, i) => p.time - points[i].time)
      .filter(dt => dt > 0).sort((a, b) => a - b);
    const cadence = intervals[Math.floor((intervals.length - 1) / 2)] || 1000;
    const threshold = Math.min(8000, Math.max(3000, cadence * 2.5));
    const marks = [];
    for (let i = 1; i < points.length; i++) {
      const current = points[i], previous = points[i - 1];
      const a = previous.row, b = current.row;
      current.gap = current.time - previous.time > threshold
        || !!b.break_before || a.session_id !== b.session_id
        || (a.vessel_id && b.vessel_id && a.vessel_id !== b.vessel_id)
        || (a.body && b.body && a.body !== b.body)
        || (Number.isFinite(a.game_ut) && Number.isFinite(b.game_ut) && b.game_ut < a.game_ut);
      if (current.gap && current.time > previous.time) {
        marks.push({ time: previous.time + 1, end: current.time, kind: "gap" });
      } else if (!current.gap && Number.isInteger(a.stage) && Number.isInteger(b.stage) && a.stage !== b.stage) {
        marks.push({ time: current.time, kind: "stage", stage: b.stage });
      }
    }
    const last = points.at(-1).time;
    const difference = Date.parse(event.real_timestamp) - start;
    // Keep an inconsistent/outlying event clock out of the replay axis.
    const eventTime = difference >= 0 && difference <= last + 120000 ? difference : null;
    if (eventTime !== null) {
      if (eventTime > last) marks.push({ time: last + 1, end: eventTime, kind: "gap" });
      marks.push({ time: eventTime, kind: "event" });
    }
    marks.sort((a, b) => a.time - b.time);
    return { points, marks, duration: Math.max(last, eventTime ?? 0), eventTime };
  }

  function at(record, time) {
    const points = record.points;
    let low = 0, high = points.length;
    while (low < high) {
      const mid = (low + high) >>> 1;
      if (points[mid].time <= time) low = mid + 1;
      else high = mid;
    }
    const point = points[low - 1], next = points[low];
    if (!point || (time > point.time && (!next || next.gap))) return null;
    return point;
  }

  function path(g, points, fill, line) {
    g.beginPath();
    points.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y));
    if (fill) {
      g.closePath();
      g.fillStyle = fill;
      g.fill();
    }
    if (line) {
      g.strokeStyle = line;
      g.stroke();
    }
  }

  function vehicle(g, x, y, scale, firing, accent) {
    g.save();
    g.translate(x, y);
    g.scale(scale, scale);
    if (firing) {
      const plume = g.createLinearGradient(0, 15, 0, 51);
      plume.addColorStop(0, "#fff4d1");
      plume.addColorStop(.4, accent);
      plume.addColorStop(1, "#14243500");
      path(g, [[-7, 14], [0, 51], [7, 14]], plume);
    }
    path(g, [[-17,-6],[-26,15],[-35,26],[-25,26],[-10,9],[10,9],[25,26],[35,26],[26,15],[17,-6]], "#667c8e", "#c5d0da");
    path(g, [[-18,11],[-16,-12],[-10,-19],[-10,-28],[10,-28],[10,-19],[16,-12],[18,11]], "#dce6e9", "#2c4257");
    path(g, [[0,-27],[10,-27],[10,-19],[16,-12],[18,11],[0,11]], "#98aeba");
    path(g, [[-7,-21],[7,-21],[8,-13],[-8,-13]], "#315d75");
    path(g, [[-17,3],[17,3]], null, accent);
    path(g, [[0,-28],[0,-36],[8,-42]], null, "#e1ecf5");
    g.restore();
  }

  function scene(canvas, height, throttle, progress, camera, label, accent, scaleHeight) {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    const ratio = Math.min(2, window.devicePixelRatio || 1);
    const width = Math.round(w * ratio), pixels = Math.round(h * ratio);
    if (canvas.width !== width) canvas.width = width;
    if (canvas.height !== pixels) canvas.height = pixels;
    const g = canvas.getContext("2d");
    if (!g) return;
    g.setTransform(ratio, 0, 0, ratio, 0, 0);
    const sky = g.createLinearGradient(0, 0, 0, h);
    sky.addColorStop(0, "#080f1c");
    sky.addColorStop(1, "#1a2e40");
    g.fillStyle = sky;
    g.fillRect(0, 0, w, h);
    for (let i = 1; i < 53; i++) {
      g.fillStyle = i % 4 ? "#cad8ea60" : "#e7f2ffbd";
      g.fillRect(((i * 147.71) % 997) / 997 * w, ((i * 83.27) % 389) / 389 * h * .79, i % 7 ? 1 : 2, i % 7 ? 1 : 2);
    }
    const follow = camera === "follow", horizon = h * (follow ? .83 : .72);
    const terrain = [[-.18,0],[.01,-.06],[.20,-.04],[.30,-.015],[.46,-.025],
      [.57,-.012],[.64,-.018],[.72,-.012],[.81,-.067],[.91,-.053],[1.2,-.04]]
      .map(([x,y]) => [x*w-(follow ? progress*w*.1 : 0), horizon+y*h]);
    g.lineWidth = 1.4;
    path(g, [...terrain,[w,h],[0,h]], "#34414b");
    path(g, terrain, null, "#8191a0");
    path(g, [[0,horizon+12],[w*.16,horizon+20],[w*.35,horizon+10],[w*.60,horizon+19],
      [w*.86,horizon+9],[w,h],[0,h]], "#212e3b");
    if (!Number.isFinite(height)) {
      g.font = "600 13px system-ui";
      g.textAlign = "center";
      g.fillStyle = "#dce7ee";
      g.fillText(label, w / 2, h * .46, w - 24);
      return;
    }
    const horizontal = follow ? .49 : .19 + .56 * progress;
    const visualHeight = Math.pow(Math.max(0, Math.min(1, height / scaleHeight)), .62);
    const size = follow ? Math.min(1.05, w / 320) : Math.min(.69, w / 400);
    const x = w * horizontal, y = horizon - 26 * size - visualHeight * h * .56;
    if (!follow) {
      g.setLineDash([3,5]);
      path(g, [[x,y],[x,horizon]], null, "#83e7d36b");
      g.setLineDash([]);
    }
    vehicle(g, x, y, size, throttle > .03, accent);
  }

  return { track, at, scene };
})();
