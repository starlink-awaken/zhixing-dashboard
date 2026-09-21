/**
 * Zhixing Dashboard — Unified Data Access Layer
 *
 * Provides a single, consistent interface for all panels to read from D.
 * Eliminates scattered getDashData/pickDashData patterns and field name ambiguity.
 *
 * Usage:
 *   ZhixingData.get('portfolio.counts.done', 0)
 *   ZhixingData.getPortfolio()
 *   ZhixingData.getNextActions()
 *   ZhixingData.getKnowledgeHealth()
 */
(function () {
  'use strict';
  var D = window.D || {};

  function getPath(path, fallback) {
    var parts = path.split('.');
    var current = D;
    for (var i = 0; i < parts.length; i++) {
      if (current == null || typeof current !== 'object') return fallback;
      current = current[parts[i]];
      if (current === undefined) return fallback;
    }
    return current;
  }

  function getArray(path) {
    var val = getPath(path, []);
    return Array.isArray(val) ? val : [];
  }

  function getDict(path) {
    var val = getPath(path, {});
    return val && typeof val === 'object' && !Array.isArray(val) ? val : {};
  }

  window.ZhixingData = {
    get: getPath,
    getArray: getArray,
    getDict: getDict,

    // Portfolio
    getPortfolio: function () { return getDict('portfolio'); },
    getPortfolioActual: function () { return getPath('portfolio.actual', 0); },
    getPortfolioCounts: function () { return getDict('portfolio.counts'); },
    getBets: function () { return getArray('portfolio.bet_records'); },
    getNonterminalBets: function () { return getArray('portfolio.nonterminal'); },

    // Actions
    getNextActions: function () { return getArray('next_actions'); },
    getSafetyBoundings: function () { return getArray('safety_boundaries'); },

    // Agents
    getLiveAgents: function () { return getArray('live_agents'); },
    getAgents: function () { return getArray('agents'); },
    getCurrentTeam: function () { return getArray('current_team'); },

    // Gates
    getGates: function () { return getArray('gates'); },
    getRoadmap: function () { return getDict('roadmap'); },

    // Knowledge
    getKnowledgeHealth: function () { return getDict('knowledge_health'); },
    getKnowledgeGrowth: function () { return getArray('knowledge_growth'); },
    getExperienceNetwork: function () { return getDict('experience_network'); },
    getSkillInventory: function () { return getDict('skill_inventory'); },
    getDocuments: function () { return getArray('documents'); },

    // System
    getMetricsKpi: function () { return getDict('metrics_kpi'); },
    getSourceStates: function () { return getDict('source_states'); },
    getLiveSources: function () { return getDict('live_sources'); },
    getGeneratedAt: function () { return getPath('generated_at', ''); },
    getObservedAt: function () { return getPath('observed_at', ''); },

    // Scene
    getSceneCards: function () { return getDict('scene_cards'); },
    getJourneyExecutions: function () { return getArray('journey_executions'); },
    getConnectors: function () { return getDict('connectors'); },

    // Compute
    getCompute: function () { return getDict('compute'); },
    getReferenceCell: function () { return getDict('reference_cell'); },

    // Strategic
    getStrategic: function () { return getDict('strategic'); },
    getCrossPlaneMesh: function () { return getDict('strategic.cross_plane_mesh'); },

    // Refresh
    getRefresh: function () { return getDict('refresh'); },
    getLocalServer: function () { return getDict('local_server'); },
    getGenerationId: function () { return getPath('generation_id', ''); },

    // Utility
    getFreshnessAge: function () {
      var ts = getPath('generated_at') || getPath('observed_at');
      if (!ts) return null;
      var age = (Date.now() - new Date(ts).getTime()) / 1000;
      return isFinite(age) ? Math.max(0, Math.round(age)) : null;
    }
  };
})();
