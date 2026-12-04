/* All data visualizations on these pages use amCharts 5. */
window.VerdantCharts = (() => {
  const roots = new Map();
  const trees = new Map();
  const colors = [0x287954, 0xa2bd76, 0xd6b875, 0x6f9e9a, 0x516d51, 0xb0c8b3, 0x759052, 0xcbcf8f];
  const color = index => am5.color(colors[index % colors.length]);
  const format = new Intl.NumberFormat('en', {maximumFractionDigits: 2});

  function chartSelection(hint) {
    const panel = document.getElementById('chart-selection');
    const detail = document.getElementById('chart-detail');
    const clear = document.getElementById('chart-clear');
    panel.hidden = false;
    detail.textContent = hint;
    clear.onclick = () => {
      detail.textContent = hint;
      clear.hidden = true;
    };
    return text => {
      detail.textContent = text;
      clear.hidden = false;
    };
  }

  // Put the tooltip on the mark itself so it works without a chart cursor.
  function inspectMark(mark, tooltipText, select, describe, focusGroup) {
    mark.setAll({
      tooltipText,
      interactive: true,
      focusable: true,
      focusableGroup: focusGroup,
      hoverOnFocus: true,
      ariaLabel: tooltipText.replaceAll('\n', '. '),
      cursorOverStyle: 'pointer'
    });
    mark.states.create('hover', {stroke: am5.color(0x142f26), strokeWidth: 2, strokeOpacity: 1});
    mark.events.on('click', ({target}) => {
      const data = target.dataItem?.dataContext;
      if (data) select(describe(data));
    });
  }
  function clean(id) {
    roots.get(id)?.dispose(); roots.delete(id); trees.delete(id);
    document.getElementById(id).replaceChildren();
  }
  function empty(id, title = 'No values to chart', detail = 'Try a different metric or selection. Environmental estimates require documented product factors.') {
    clean(id);
    const box = document.createElement('div'); box.className = 'chart-empty';
    const symbol = document.createElement('span'); symbol.className = 'empty-symbol'; symbol.textContent = '✧';
    const heading = document.createElement('strong'); heading.textContent = title;
    const paragraph = document.createElement('p'); paragraph.textContent = detail;
    box.append(symbol, heading, paragraph); document.getElementById(id).append(box);
  }
  function root(id) {
    clean(id);
    const r = am5.Root.new(id); roots.set(id, r);
    const theme = am5.Theme.new(r);
    theme.rule('Label').setAll({fontFamily:'DM Sans, system-ui, sans-serif', fontSize:13, fill:am5.color(0x6c7b75)});
    theme.rule('Grid').setAll({stroke:am5.color(0xdce5d8), strokeOpacity:.65});
    theme.rule('AxisLabel').setAll({fontSize:12});
    theme.rule('Tooltip').setAll({animationDuration:100});
    const themes = [theme];
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) themes.unshift(am5themes_Animated.new(r));
    r.setThemes(themes);
    r.numberFormatter.setAll({numberFormat:'#,###.##', smallNumberThreshold:0.01});
    return r;
  }
  function xy(r, horizontal = false) {
    return r.container.children.push(am5xy.XYChart.new(r, {
      panX:false, panY:false, wheelX:'none', wheelY:'none',
      layout:r.verticalLayout, paddingTop:10, paddingRight:22, paddingBottom:0,
      paddingLeft:horizontal ? 0 : 4
    }));
  }
  function catAxis(r, chart, axis, field, data, horizontal = false) {
    const renderer = horizontal ? am5xy.AxisRendererY.new(r, {minGridDistance:20, inversed:true})
      : am5xy.AxisRendererX.new(r, {minGridDistance:35});
    renderer.grid.template.setAll({visible:false});
    renderer.labels.template.setAll({oversizedBehavior:'truncate', maxWidth:horizontal ? 133 : 115, fontSize:12});
    const a = chart[axis].push(am5xy.CategoryAxis.new(r, {categoryField:field, renderer}));
    a.data.setAll(data); return a;
  }
  function valueAxis(r, chart, axis, options = {}) {
    const renderer = axis === 'xAxes' ? am5xy.AxisRendererX.new(r, {minGridDistance:55}) : am5xy.AxisRendererY.new(r, {minGridDistance:42});
    renderer.labels.template.setAll({fontSize:12});
    return chart[axis].push(am5xy.ValueAxis.new(r, {renderer, extraMax:.12, numberFormat:'#a', ...options}));
  }
  function legend(r, chart) {
    return chart.children.push(am5.Legend.new(r, {centerX:am5.p50, x:am5.p50, marginTop:12, useDefaultMarker:true}));
  }
  function line(id, data, field) {
    if (!data.some(d => d[field] !== null)) return empty(id);
    const r = root(id), chart = xy(r);
    const points = data.map(d => ({...d, display: new Date(`${d.month}-01T00:00:00`).toLocaleDateString('en', {month:'short', year:'2-digit'})}));
    const x = catAxis(r, chart, 'xAxes', 'display', points), y = valueAxis(r, chart, 'yAxes', {min:0});
    x.get('renderer').set('minGridDistance', 65);
    const select = chartSelection('Select a month for details. Drag across months to zoom.');
    const tooltip = '{month}\n{valueY.formatNumber("#,###.##")}\nCoverage: {coverage.formatNumber("#.0")}%';
    const s = chart.series.push(am5xy.LineSeries.new(r, {xAxis:x, yAxis:y, categoryXField:'display', valueYField:field,
      connect:false, stroke:color(0), fill:color(0)}));
    s.strokes.template.setAll({strokeWidth:2.5}); s.fills.template.setAll({visible:true, fillOpacity:.09});
    s.bullets.push(() => {
      const point = am5.Circle.new(r, {radius:5, fill:color(0), stroke:am5.color(0xffffff), strokeWidth:2});
      inspectMark(point, tooltip, select, d => `${d.month}: ${format.format(d[field])} · ${format.format(d.coverage)}% coverage`, 'months');
      return am5.Bullet.new(r, {sprite:point});
    });
    s.data.setAll(points); chart.set('cursor', am5xy.XYCursor.new(r, {behavior:'zoomX', xAxis:x}));
    s.appear(400);
  }
  function bars(id, data, category, field, unit) {
    if (!data.some(d => d[field] !== null)) return empty(id);
    const r = root(id), chart = xy(r, true);
    const y = catAxis(r, chart, 'yAxes', category, data, true), x = valueAxis(r, chart, 'xAxes', {min:0});
    const series = chart.series.push(am5xy.ColumnSeries.new(r, {xAxis:x, yAxis:y, categoryYField:category, valueXField:field,
      fill:color(0), stroke:color(0)}));
    series.columns.template.setAll({height:am5.percent(56), cornerRadiusTR:4, cornerRadiusBR:4, strokeOpacity:0});
    series.columns.template.adapters.add('fill', (_, target) => color((target.dataItem?.dataContext?.colorIndex) || 0));
    const select = chartSelection('Select a market to keep its value in view.');
    inspectMark(series.columns.template,
      `{${category}}: {valueX.formatNumber("#,###.##")}${unit}\nCoverage: {coverage.formatNumber("#.0")}%`,
      select, d => `${d[category]}: ${format.format(d[field])}${unit} · ${format.format(d.coverage)}% coverage`, 'markets');
    series.data.setAll(data); series.appear(400);
  }
  function stacked(id, data, regions) {
    if (!data.some(d => d.value !== null)) return empty(id);
    const r = root(id), chart = xy(r, true);
    const y = catAxis(r, chart, 'yAxes', 'category', data, true), x = valueAxis(r, chart, 'xAxes', {min:0});
    const select = chartSelection('Select a segment for details. Use the legend to show or hide regions.');
    regions.forEach((region, i) => {
      const field = `region_${i}`;
      const s = chart.series.push(am5xy.ColumnSeries.new(r, {name:region, xAxis:x, yAxis:y, stacked:true,
        categoryYField:'category', valueXField:field, fill:color(i), stroke:color(i)}));
      s.columns.template.setAll({height:am5.percent(55), strokeOpacity:0});
      inspectMark(s.columns.template, `${region}\n{categoryY}: {valueX.formatNumber("#,###.##")}`,
        select, d => `${d.category} in ${region}: ${format.format(d[field])}`, field);
      s.data.setAll(data);
    });
    const l = legend(r, chart); l.labels.template.set('fontSize', 9); l.markers.template.setAll({width:8, height:8}); l.data.setAll(chart.series.values);
  }
  function scatter(id, data, options) {
    const valid = data.filter(d => d[options.y] !== null && Number.isFinite(d[options.x]) && Number.isFinite(d[options.y]));
    if (!valid.length) return empty(id, options.emptyTitle, options.emptyDetail);
    const r = root(id), chart = xy(r);
    const x = valueAxis(r, chart, 'xAxes', {extraMin:.07, extraMax:.18}), y = valueAxis(r, chart, 'yAxes', {extraMin:.1, extraMax:.2});
    const s = chart.series.push(am5xy.LineSeries.new(r, {xAxis:x, yAxis:y, valueXField:options.x, valueYField:options.y,
      strokeOpacity:0}));
    s.strokes.template.set('visible', false);
    const select = chartSelection('Select a point to keep its figures in view.');
    const maxUnits = Math.max(...valid.map(d => d.units || 1));
    s.bullets.push((r, series, item) => {
      const d = item.dataContext;
      const container = am5.Container.new(r, {});
      const circle = container.children.push(am5.Circle.new(r, {radius:options.market ? 7 + Math.sqrt((d.units || 1) / maxUnits) * 13 : 7,
        fill:options.market && d.score >= 65 ? color(0) : color(options.market ? 1 : 0), fillOpacity:.75,
        stroke:am5.color(0xffffff), strokeWidth:2}));
      if (options.market) container.children.push(am5.Label.new(r, {text:d.code, centerX:am5.p50, centerY:am5.p50,
        fontSize:8, fontWeight:'600', fill:am5.color(0x153d31), populateText:true, paddingTop:0,paddingBottom:0}));
      inspectMark(circle, options.tooltip, select, row => options.market
        ? `${row.name}: ${format.format(row.margin)}% margin · ${format.format(row.growth)}% unit growth · score ${format.format(row.score)}`
        : `${row.name}: ${format.format(row.revenue)} revenue · ${format.format(row.value)} contribution`,
        'points');
      return am5.Bullet.new(r, {sprite:container});
    });
    if (options.quadrant) {
      for (const [axis, field] of [[x, options.x], [y, options.y]]) {
        const values = valid.map(d => d[field]).sort((a,b) => a-b);
        const middle = Math.floor(values.length / 2);
        const median = values.length % 2 ? values[middle] : (values[middle-1] + values[middle]) / 2;
        const range = axis.createAxisRange(axis.makeDataItem({value:median}));
        range.get('grid').setAll({stroke:am5.color(0x8ca482), strokeDasharray:[4,4], strokeOpacity:.8, visible:true});
      }
    }
    s.data.setAll(valid);
    s.appear(400);
  }
  function tree(id, data) {
    if (!data.children.length) return empty(id);
    const r = root(id);
    const s = r.container.children.push(am5hierarchy.Treemap.new(r, {singleBranchOnly:true, downDepth:1, initialDepth:1,
      upDepth:0, valueField:'value', categoryField:'name', childDataField:'children', nodePaddingOuter:3, nodePaddingInner:3}));
    s.get('colors').set('colors', colors.map(c => am5.color(c)));
    s.rectangles.template.setAll({cornerRadiusTL:5, cornerRadiusTR:5, cornerRadiusBL:5, cornerRadiusBR:5, strokeWidth:2, stroke:am5.color(0xffffff)});
    s.labels.template.setAll({fontSize:13, fill:am5.color(0xffffff), oversizedBehavior:'truncate', text:'{name}', paddingLeft:8, paddingRight:8});
    s.labels.template.adapters.add('forceHidden', (_, target) => target.dataItem?.get('depth') === 0);
    s.nodes.template.setAll({tooltipText:'{name}: {sum.formatNumber("#,###.##")}', cursorOverStyle:'pointer'});
    s.data.setAll([data]); s.set('selectedDataItem', s.dataItems[0]); trees.set(id, s);
  }
  function resetTree(id) { const s = trees.get(id); if (s) s.set('selectedDataItem', s.dataItems[0]); }
  function heatmap(id, data) {
    if (!data.length) return empty(id, 'No demand records', 'Change your filters to include available sales.');
    const r = root(id), chart = xy(r, true);
    const categories = [...new Set(data.map(d => d.category))].sort().map(category => ({category}));
    const branches = [...new Set(data.map(d => d.branch))].sort().map(branch => ({branch}));
    const x = catAxis(r, chart, 'xAxes', 'category', categories), y = catAxis(r, chart, 'yAxes', 'branch', branches, true);
    x.get('renderer').labels.template.setAll({fontSize:11, maxWidth:100, oversizedBehavior:'wrap', textAlign:'center'});
    y.get('renderer').labels.template.setAll({fontSize:12, maxWidth:110});
    const max = Math.max(...data.map(d => d.units),1);
    const shades = [0xeaf1e2, 0xd3e4bc, 0xb0cb91, 0x7fa45d, 0x4e824b, 0x245e3e];
    const s = chart.series.push(am5xy.ColumnSeries.new(r, {xAxis:x, yAxis:y, categoryXField:'category', categoryYField:'branch', valueField:'units'}));
    s.columns.template.setAll({width:am5.percent(94), height:am5.percent(85), strokeOpacity:0, cornerRadiusTL:3,cornerRadiusTR:3,cornerRadiusBL:3,cornerRadiusBR:3});
    s.columns.template.adapters.add('fill', (_, target) => am5.color(shades[Math.min(5,Math.floor((target.dataItem?.dataContext?.units || 0) / max * 6))]));
    const select = chartSelection('Select a cell to keep the branch, category, and units sold in view.');
    inspectMark(s.columns.template, '{branch} · {category}\n{units.formatNumber("#,###")} units sold',
      select, d => `${d.branch} · ${d.category}: ${format.format(d.units)} units sold`, 'cells');
    s.data.setAll(data);
  }
  function comparison(id, result) {
    const data = ['revenue','profit'].map(key => ({name:key === 'revenue' ? 'Revenue' : 'Reported profit', current:result.current[key], projected:result.projected[key]}));
    const r = root(id), chart = xy(r);
    const x = catAxis(r, chart, 'xAxes', 'name', data), y = valueAxis(r, chart, 'yAxes', {min:Math.min(0, ...data.flatMap(d => [d.current,d.projected]))});
    const select = chartSelection('Select a bar for the difference. Use the legend to show or hide a series.');
    for (const [i,key] of ['current','projected'].entries()) {
      const label = i ? 'Projected' : 'Current';
      const s = chart.series.push(am5xy.ColumnSeries.new(r, {name:label, xAxis:x,yAxis:y,categoryXField:'name',valueYField:key,
        fill:color(i ? 0 : 1), stroke:color(i ? 0 : 1)}));
      s.columns.template.setAll({width:am5.percent(50),cornerRadiusTL:4,cornerRadiusTR:4,strokeOpacity:0});
      inspectMark(s.columns.template, `{categoryX}\n${label}: {valueY.formatNumber("#,###.##")}`,
        select, d => `${d.name} · Current: ${format.format(d.current)} · Projected: ${format.format(d.projected)} · Change: ${format.format(d.projected - d.current)}`, key);
      s.data.setAll(data);
    }
    legend(r, chart).data.setAll(chart.series.values);
  }
  window.addEventListener('pagehide', () => roots.forEach(r => r.dispose()));
  return {line,bars,stacked,scatter,tree,resetTree,heatmap,comparison,empty};
})();
