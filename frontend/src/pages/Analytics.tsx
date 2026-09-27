import { Card, Col, DatePicker, Row, Select } from "antd";
import ReactECharts from "echarts-for-react";
import { useEffect, useState } from "react";
import api from "../api";

export default function Analytics() {
  const [data, setData] = useState<any>(null);
  const [range, setRange] = useState<any>(null);
  const [days, setDays] = useState(30);

  const load = async () => {
    const params: any = {};
    if (range?.[0]) params.start = range[0].startOf("day").toISOString();
    if (range?.[1]) params.end = range[1].endOf("day").toISOString();
    const { data } = await api.get("/analytics", { params });
    setData(data);
  };
  useEffect(() => { load(); }, [range]);

  if (!data) return null;
  const bar = (rows: any[], name: string) => ({
    tooltip: { trigger: "axis" },
    xAxis: { type: "category", data: rows.map((x) => x.name || x.label) },
    yAxis: { type: "value" },
    series: [{ type: "bar", name, data: rows.map((x) => x.count || x.value) }],
  });

  return (
    <div>
      <div className="page-title">
        <div>
          <h2>数据分析</h2>
          <p>漏斗、渠道、城市、薪资、趋势和卡点</p>
        </div>
        <DatePicker.RangePicker onChange={setRange} />
      </div>
      <Row gutter={[16, 16]}>
        <Col span={12}><Card title="转化漏斗"><ReactECharts style={{ height: 280 }} option={{
          tooltip: { trigger: "item" },
          series: [{ type: "funnel", data: data.funnel.map((x: any) => ({ name: x.label, value: x.value })) }],
        }} /></Card></Col>
        <Col span={12}><Card title={`状态分布 · 卡点 ${data.bottleneck || "-"}`}><ReactECharts style={{ height: 280 }} option={bar(data.status_counts, "数量")} /></Card></Col>
        <Col span={12}><Card title="渠道拆解"><ReactECharts style={{ height: 280 }} option={bar(data.by_source, "投递")} /></Card></Col>
        <Col span={12}><Card title="城市拆解"><ReactECharts style={{ height: 280 }} option={bar(data.by_city, "投递")} /></Card></Col>
        <Col span={12}><Card title="行业拆解"><ReactECharts style={{ height: 280 }} option={bar(data.by_industry, "投递")} /></Card></Col>
        <Col span={12}><Card title="岗位类型"><ReactECharts style={{ height: 280 }} option={bar(data.by_job_type, "投递")} /></Card></Col>
        <Col span={24}>
          <Card title="近 30 天趋势" extra={<Select value={days} onChange={setDays} options={[{ value: 7, label: "7 天" }, { value: 30, label: "30 天" }, { value: 90, label: "90 天" }]} />}>
            <ReactECharts style={{ height: 320 }} option={{
              tooltip: { trigger: "axis" },
              legend: { data: ["投递", "面试"] },
              xAxis: { type: "category", data: data.trend.slice(-days).map((x: any) => x.date.slice(5)) },
              yAxis: { type: "value" },
              series: [
                { name: "投递", type: "line", data: data.trend.slice(-days).map((x: any) => x.applied) },
                { name: "面试", type: "line", data: data.trend.slice(-days).map((x: any) => x.interview) },
              ],
            }} />
          </Card>
        </Col>
        <Col span={24}>
          <Card title="时效与薪资">
            平均响应 {data.timing.avg_response_days} 天 · 平均流程 {data.timing.avg_process_days} 天 · 平均轮次 {data.timing.avg_rounds}
            · 期望均薪 {data.salary.expect_avg} · Offer 均薪 {data.salary.offer_avg}
          </Card>
        </Col>
      </Row>
    </div>
  );
}
