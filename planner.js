/* ctv-planner-it — JS port of planner.py (same formulas, same results).
   Works in the browser (window.CTVPlanner) and in Node (module.exports). */
(function (root) {
  "use strict";
  var MAX_N = 60;

  function coviewingFactor(amrInd, amrHh) {
    if (amrInd <= 0 || amrHh <= 0) throw new Error("average audiences must be > 0");
    if (amrInd < amrHh) throw new Error("individuals audience must be >= households audience");
    return amrInd / amrHh;
  }

  function coviewingRolling(series, windowSize) {
    windowSize = windowSize || 2;
    if (windowSize < 1) throw new Error("window must be >= 1");
    series.forEach(function (v) { if (v < 1) throw new Error("co-viewing must be >= 1"); });
    return series.map(function (_, i) {
      if (i + 1 < windowSize) return null;
      var s = 0;
      for (var j = i + 1 - windowSize; j <= i; j++) s += series[j];
      return s / windowSize;
    });
  }

  function coviewingCurrent(series, windowSize) {
    windowSize = windowSize || 2;
    if (series.length < windowSize) throw new Error("need at least " + windowSize + " periods");
    var r = coviewingRolling(series, windowSize);
    return r[r.length - 1];
  }

  function grossContacts(impressions, coviewing) {
    if (impressions < 0) throw new Error("impressions must be >= 0");
    if (coviewing < 1) throw new Error("co-viewing must be >= 1");
    return impressions * coviewing;
  }

  function exposurePmf(mean, model, k, nMax) {
    model = model || "nbd"; k = k === undefined ? 1 : k; nMax = nMax === undefined ? MAX_N : nMax;
    if (mean < 0) throw new Error("mean must be >= 0");
    var p, n;
    if (model === "poisson") {
      p = [Math.exp(-mean)];
      for (n = 1; n <= nMax; n++) p.push(p[n - 1] * mean / n);
      return p;
    }
    if (model === "nbd") {
      if (k <= 0) throw new Error("k must be > 0");
      var q = mean / (k + mean);
      p = [Math.pow(k / (k + mean), k)];
      for (n = 1; n <= nMax; n++) p.push(p[n - 1] * (n + k - 1) / n * q);
      return p;
    }
    throw new Error("model must be 'nbd' or 'poisson'");
  }

  function sum(a, from, to) { var s = 0; for (var i = from; i < to; i++) s += a[i]; return s; }

  function reachShare(mean, model, k) { return 1 - exposurePmf(mean, model, k, 0)[0]; }

  function expectedCapped(mean, cap, model, k) {
    var p = exposurePmf(mean, model, k, cap), below = 0;
    for (var n = 0; n < cap; n++) below += n * p[n];
    return below + cap * (1 - sum(p, 0, cap));
  }

  function solveCappedMean(target, cap, model, k) {
    if (cap < 1) throw new Error("cap must be >= 1");
    if (target >= cap) throw new Error("impressions per device >= cap: the plan cannot be delivered with this cap");
    var lo = target, hi = target * 2 + 1;
    while (expectedCapped(hi, cap, model, k) < target) {
      hi *= 2;
      if (hi > 1e7) throw new Error("cap too tight for this plan");
    }
    for (var i = 0; i < 200; i++) {
      var mid = (lo + hi) / 2;
      if (expectedCapped(mid, cap, model, k) < target) lo = mid; else hi = mid;
    }
    return (lo + hi) / 2;
  }

  function cappedPmf(mean, cap, model, k) {
    var p = exposurePmf(mean, model, k, cap);
    var out = p.slice(0, cap);
    out.push(1 - sum(p, 0, cap));
    return out;
  }

  function reachPlus(pmf, upTo) {
    upTo = upTo || 10;
    var out = [];
    for (var n = 1; n <= upTo; n++) out.push(Math.max(0, 1 - sum(pmf, 0, Math.min(n, pmf.length))));
    return out;
  }

  function cpmVsCpmc(cost, impressions, contacts) {
    if (impressions <= 0 || contacts <= 0) throw new Error("impressions and contacts must be > 0");
    return [cost / impressions * 1000, cost / contacts * 1000];
  }

  function planPublisher(pub, uDev, uPer, model, k, windowSize) {
    if (uDev <= 0 || uPer <= 0) throw new Error("universes must be > 0");
    var cov = coviewingCurrent(pub.coviewing_series, windowSize);
    var contacts = grossContacts(pub.impressions, cov);
    var cost = pub.impressions / 1000 * pub.cpm;
    var c = cpmVsCpmc(cost, pub.impressions, contacts);
    var mDev = pub.impressions / uDev, pmf;
    if (pub.cap) {
      pmf = cappedPmf(solveCappedMean(mDev, pub.cap, model, k), pub.cap, model, k);
    } else {
      pmf = exposurePmf(mDev, model, k);
    }
    var devReach = 1 - pmf[0];
    var mPer = contacts / uPer;
    var perReach = reachShare(mPer, model, k);
    return {
      name: pub.name, impressions: pub.impressions, coviewing: cov, gross_contacts: contacts,
      cost: cost, cpm: c[0], cpmc: c[1], device_mean: mDev, device_reach: devReach,
      device_frequency: devReach > 0 ? mDev / devReach : 0,
      person_reach: perReach, person_frequency: perReach > 0 ? mPer / perReach : 0,
      reach_plus: reachPlus(pmf, 10)
    };
  }

  function combinedReach(reaches) {
    var prod = 1;
    reaches.forEach(function (r) {
      if (r < 0 || r > 1) throw new Error("each reach must be between 0 and 1");
      prod *= 1 - r;
    });
    return 1 - prod;
  }

  function planCampaign(d) {
    var model = d.model || "nbd", k = d.k === undefined ? 1 : d.k, w = d.window || 2;
    var uDev = d.universe_devices, uPer = d.universe_persons;
    var res = d.publishers.map(function (p) { return planPublisher(p, uDev, uPer, model, k, w); });
    var imps = 0, contacts = 0, cost = 0, sumPer = 0;
    res.forEach(function (r) { imps += r.impressions; contacts += r.gross_contacts; cost += r.cost; sumPer += r.person_reach; });
    var c = cpmVsCpmc(cost, imps, contacts);
    var devReach = combinedReach(res.map(function (r) { return r.device_reach; }));
    var perReach = combinedReach(res.map(function (r) { return r.person_reach; }));
    return {
      model: model, k: k, window: w, universe_devices: uDev, universe_persons: uPer,
      publishers: res,
      total: {
        impressions: imps, gross_contacts: contacts, cost: cost, cpm: c[0], cpmc: c[1],
        device_reach: devReach, device_frequency: devReach ? imps / uDev / devReach : 0,
        person_reach: perReach, person_frequency: perReach ? contacts / uPer / perReach : 0,
        sum_of_person_reach: sumPer
      }
    };
  }

  var api = {
    coviewingFactor: coviewingFactor, coviewingRolling: coviewingRolling, coviewingCurrent: coviewingCurrent, grossContacts: grossContacts,
    exposurePmf: exposurePmf, reachShare: reachShare, expectedCapped: expectedCapped,
    solveCappedMean: solveCappedMean, cappedPmf: cappedPmf, reachPlus: reachPlus,
    cpmVsCpmc: cpmVsCpmc, planPublisher: planPublisher, combinedReach: combinedReach,
    planCampaign: planCampaign
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.CTVPlanner = api;
})(this);
