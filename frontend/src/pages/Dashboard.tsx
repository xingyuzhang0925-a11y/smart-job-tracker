import { Card, Col, List, Row, Statistic, Tag } from "antd";
import { useEffect, useState } from "react";
import ReactECharts from "echarts-for-react";
import { useNavigate } from "react-router-dom";
import api from "../api";

export default function Dashboard() {
  const nav = useNavigate();
  const [data, setData] = useState<any>(null);
  const [todos, setTodos] = useState<any>({ today_interviews: [], overdue: [], upcoming: [] });
  const [insights, setInsights] = useState<string[]>([]);

  useEffect(() => {
    api.get("/analytics").then((r) => setData(r.data));
    api.get("/reminders/todos").then((r) => setTodos(r.data));
    api.get("/analytics/insights").then((r) => setInsights(r.data.items || []));
  }, []);

  const summary = data?.summary || {};
  return (
    <div>
      <div className="page-title">
        <div>
          <h2>工作台</h2>
          <p>今天该跟进什么、漏斗走到哪、系统建议你先做什么</p>
        </div>
      </div>
      <Row gutter={[16, 16]}>
        {[
          ["在投数量", summary.active, "条"],
          ["面试中", summary.interviewing, "条"],
          ["Offer", summary.offers, "个"],
          ["本周投递", summary.applied_week, "条"],
          ["逾期跟进", summary.overdue, "条"],
          ["今日面试", summary.today_interviews, "场"],
        ].map(([t, v, s]) => (
          <Col xs={12} md={8} xl={4} key={String(t)}>
            <Card className="stat-card">
              <Statistic title={t as string} value={v || 0} suffix={s as string} />
            </Card>
          </Col>
        ))}
      </Row>
      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} lg={14}>
          <Card title="转化漏斗">
            <ReactECharts style={{ height: 280 }} option={{
              tooltip: { trigger: "item" },
              series: [{
                type: "funnel",
                left: "12%",
                width: "76%",
                data: (data?.funnel || []).map((x: any) => ({ name: x.label, value: x.value })),
              }],
            }} />
          </Card>
        </Col>
        <Col xs={24} lg={10}>
          <Card title="智能洞察">
            {insights.map((x, i) => <div className="insight-item" key={i}>{x}</div>)}
          </Card>
        </Col>
      </Row>
      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} md={8}>
          <Card title="今日面试">
            <List
              dataSource={todos.today_interviews}
              locale={{ emptyText: "今天没有面试" }}
              renderItem={(item: any) => (
                <List.Item onClick={() => nav(`/applications/${item.id}`)} style={{ cursor: "pointer" }}>
                  {item.company} · {item.position}
                </List.Item>
              )}
            />
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card title="逾期跟进">
            <List
              dataSource={todos.overdue}
              locale={{ emptyText: "没有逾期事项" }}
              renderItem={(item: any) => (
                <List.Item>
                  <Tag color="red">逾期</Tag> {item.title}
                </List.Item>
              )}
            />
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card title="即将到期">
            <List
              dataSource={todos.upcoming}
              locale={{ emptyText: "近两天较轻松" }}
              renderItem={(item: any) => <List.Item>{item.title}</List.Item>}
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
}
