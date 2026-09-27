import { Button, Card, Form, Input, Select, Tag, message } from "antd";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api";
import type { Application } from "../types";

export default function Assistant() {
  const nav = useNavigate();
  const [apps, setApps] = useState<Application[]>([]);
  const [parsed, setParsed] = useState<any>(null);
  const [llm, setLlm] = useState(false);
  const [questions, setQuestions] = useState<string[]>([]);
  const [review, setReview] = useState("");

  useEffect(() => {
    api.get("/applications").then((r) => setApps(r.data));
    api.get("/ai/status").then((r) => setLlm(r.data.llm_enabled));
  }, []);

  return (
    <div>
      <div className="page-title">
        <div>
          <h2>智能助手</h2>
          <p>解析 JD、匹配说明、面试题和复盘。当前模型：{llm ? "已配置 LLM" : "规则引擎兜底"}</p>
        </div>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
        <Card title="JD / 邀约解析">
          <Form layout="vertical" onFinish={async (v) => {
            const { data } = await api.post("/ai/parse-jd", { text: v.text, create: v.create === "yes" });
            setParsed(data.parsed);
            if (data.created_id) {
              message.success("已生成申请");
              nav(`/applications/${data.created_id}`);
            }
          }}>
            <Form.Item name="text" rules={[{ required: true }]}><Input.TextArea rows={8} placeholder="粘贴 JD 或面试邀约全文" /></Form.Item>
            <Form.Item name="create" label="解析后" initialValue="no">
              <Select options={[{ value: "no", label: "只预览" }, { value: "yes", label: "直接创建申请" }]} />
            </Form.Item>
            <Button type="primary" htmlType="submit">解析</Button>
          </Form>
          {parsed && (
            <div style={{ marginTop: 12 }}>
              <div>公司：{parsed.company || "-"}</div>
              <div>岗位：{parsed.position || "-"}</div>
              <div>城市：{parsed.city || "-"}</div>
              <div>薪资：{parsed.salary_min || "-"} - {parsed.salary_max || "-"}</div>
              <div>年限：{parsed.years || "-"}</div>
              <div>{(parsed.skills || []).map((s: string) => <Tag key={s}>{s}</Tag>)}</div>
            </div>
          )}
        </Card>
        <Card title="模拟面试题">
          <Form layout="vertical" onFinish={async (v) => {
            const { data } = await api.post("/ai/questions", v);
            setQuestions(data.items || []);
          }}>
            <Form.Item name="application_id" label="关联申请">
              <Select allowClear options={apps.map((a) => ({ value: a.id, label: `${a.company} · ${a.position}` }))} />
            </Form.Item>
            <Form.Item name="jd_text" label="或粘贴 JD"><Input.TextArea rows={5} /></Form.Item>
            <Button type="primary" htmlType="submit">生成题目</Button>
          </Form>
          <ol>{questions.map((q) => <li key={q}>{q}</li>)}</ol>
        </Card>
        <Card title="面试复盘">
          <Form layout="vertical" onFinish={async (v) => {
            const { data } = await api.post("/ai/review", v);
            setReview(data.text);
          }}>
            <Form.Item name="application_id" label="申请" rules={[{ required: true }]}>
              <Select options={apps.map((a) => ({ value: a.id, label: `${a.company} · ${a.position}` }))} />
            </Form.Item>
            <Form.Item name="notes" label="面试笔记"><Input.TextArea rows={5} /></Form.Item>
            <Button type="primary" htmlType="submit">生成复盘</Button>
          </Form>
          <pre style={{ whiteSpace: "pre-wrap" }}>{review}</pre>
        </Card>
        <Card title="人岗匹配">
          <Form layout="vertical" onFinish={async (v) => {
            const { data } = await api.post("/ai/match", v);
            message.success(`匹配分 ${data.score}`);
            ModalLike(data);
          }}>
            <Form.Item name="application_id" label="申请" rules={[{ required: true }]}>
              <Select options={apps.map((a) => ({ value: a.id, label: `${a.company} · ${a.position}` }))} />
            </Form.Item>
            <Button type="primary" htmlType="submit">开始匹配</Button>
          </Form>
        </Card>
      </div>
    </div>
  );
}

function ModalLike(data: any) {
  message.info(data.reason);
}
