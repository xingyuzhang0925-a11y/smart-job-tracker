import { Button, Card, Input, Space, Tag, Timeline, message } from "antd";
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import api from "../api";
import AppForm from "../components/AppForm";
import type { Application, StatusItem } from "../types";

export default function ApplicationDetail() {
  const { id } = useParams();
  const nav = useNavigate();
  const [app, setApp] = useState<Application | null>(null);
  const [statuses, setStatuses] = useState<StatusItem[]>([]);
  const [note, setNote] = useState("");
  const [msg, setMsg] = useState("");

  const load = async () => {
    const [a, m] = await Promise.all([api.get(`/applications/${id}`), api.get("/meta")]);
    setApp(a.data);
    setStatuses(m.data.statuses);
  };
  useEffect(() => { load(); }, [id]);

  if (!app) return null;
  const label = (s: string) => statuses.find((x) => x.value === s)?.label || s;

  return (
    <div>
      <div className="page-title">
        <div>
          <h2>{app.company} · {app.position}</h2>
          <p>{app.city} · {app.source} · {label(app.status)}</p>
        </div>
        <Space>
          <Button onClick={async () => {
            const { data } = await api.post("/ai/match", { application_id: app.id });
            message.success(`匹配分 ${data.score}`);
            load();
          }}>重新匹配</Button>
          <Button danger onClick={async () => {
            await api.delete(`/applications/${app.id}`);
            message.success("已删除");
            nav("/applications");
          }}>删除</Button>
        </Space>
      </div>
      {app.match_score != null && (
        <Card style={{ marginBottom: 16 }}>
          <Tag color="blue">匹配分 {app.match_score}</Tag>
          <div style={{ marginTop: 8 }}>{app.match_detail}</div>
        </Card>
      )}
      <div style={{ display: "grid", gridTemplateColumns: "1.3fr .7fr", gap: 16 }}>
        <Card title="编辑申请">
          <AppForm initial={app} onOk={() => load()} />
        </Card>
        <div>
          <Card title="时间线" style={{ marginBottom: 16 }}>
            <Timeline
              items={(app.events || []).slice().reverse().map((e) => ({
                children: (
                  <div>
                    <div>{e.content || label(e.to_status)}</div>
                    <div style={{ color: "#5b6b80", fontSize: 12 }}>{e.event_at?.replace("T", " ").slice(0, 16)}</div>
                  </div>
                ),
              }))}
            />
            <Input.TextArea rows={3} value={note} onChange={(e) => setNote(e.target.value)} placeholder="添加备注" />
            <Button style={{ marginTop: 8 }} onClick={async () => {
              if (!note.trim()) return;
              await api.post(`/applications/${app.id}/events`, { type: "note", content: note });
              setNote("");
              load();
            }}>写入时间线</Button>
          </Card>
          <Card title="跟进话术">
            <Space wrap style={{ marginBottom: 8 }}>
              {["greeting", "followup", "thanks", "reject"].map((k) => (
                <Button key={k} onClick={async () => {
                  const { data } = await api.post("/ai/message", { application_id: app.id, kind: k });
                  setMsg(data.text);
                }}>
                  {{ greeting: "打招呼", followup: "追问进度", thanks: "感谢信", reject: "拒信" }[k]}
                </Button>
              ))}
            </Space>
            <Input.TextArea rows={5} value={msg} onChange={(e) => setMsg(e.target.value)} />
          </Card>
        </div>
      </div>
    </div>
  );
}
