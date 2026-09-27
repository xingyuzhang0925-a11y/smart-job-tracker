import { Button, Card, Form, Input, Modal, Space, Switch, Tag, Upload, message } from "antd";
import { useEffect, useState } from "react";
import api from "../api";
import type { Resume } from "../types";

export default function Resumes() {
  const [rows, setRows] = useState<Resume[]>([]);
  const [open, setOpen] = useState(false);
  const [cmpOpen, setCmpOpen] = useState(false);
  const [result, setResult] = useState<any[]>([]);
  const load = () => api.get("/resumes").then((r) => setRows(r.data));
  useEffect(() => { load(); }, []);

  return (
    <div>
      <div className="page-title">
        <div>
          <h2>简历库</h2>
          <p>维护多个版本，投递时选择，也可对比同一 JD 的匹配度</p>
        </div>
        <Space>
          <Button onClick={() => setCmpOpen(true)}>简历对比</Button>
          <Button type="primary" onClick={() => setOpen(true)}>新增简历</Button>
        </Space>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
        {rows.map((r) => (
          <Card key={r.id} title={r.name} extra={r.is_default ? <Tag color="green">默认</Tag> : r.version_tag}>
            <div style={{ marginBottom: 8 }}>{r.skills.map((s) => <Tag key={s}>{s}</Tag>)}</div>
            <pre style={{ whiteSpace: "pre-wrap", maxHeight: 180, overflow: "auto" }}>{r.content_text}</pre>
            <Space>
              <Button onClick={async () => { await api.put(`/resumes/${r.id}`, { is_default: true }); load(); }}>设为默认</Button>
              <Button danger onClick={async () => { await api.delete(`/resumes/${r.id}`); load(); }}>删除</Button>
            </Space>
          </Card>
        ))}
      </div>
      <Modal title="新增简历" open={open} onCancel={() => setOpen(false)} footer={null} destroyOnClose>
        <Form layout="vertical" onFinish={async (v) => {
          await api.post("/resumes", v);
          message.success("已保存");
          setOpen(false);
          load();
        }}>
          <Form.Item name="name" label="名称" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="version_tag" label="版本标签" initialValue="通用"><Input /></Form.Item>
          <Form.Item name="content_text" label="简历文本"><Input.TextArea rows={8} /></Form.Item>
          <Form.Item name="is_default" label="设为默认" valuePropName="checked"><Switch /></Form.Item>
          <Button type="primary" htmlType="submit">保存</Button>
        </Form>
        <Upload
          showUploadList={false}
          customRequest={async ({ file, onSuccess, onError }) => {
            try {
              const fd = new FormData();
              fd.append("file", file as File);
              await api.post("/resumes/upload?name=上传简历&version_tag=上传", fd);
              message.success("已解析上传文件");
              load();
              onSuccess?.({});
            } catch (e) {
              onError?.(e as Error);
            }
          }}
        >
          <Button style={{ marginTop: 12 }}>或上传 PDF / TXT</Button>
        </Upload>
      </Modal>
      <Modal title="多简历对比" open={cmpOpen} onCancel={() => setCmpOpen(false)} footer={null} width={720}>
        <Form layout="vertical" onFinish={async (v) => {
          const { data } = await api.post("/ai/compare", { jd_text: v.jd_text, resume_ids: rows.map((r) => r.id) });
          setResult(data.items || []);
        }}>
          <Form.Item name="jd_text" label="粘贴 JD" rules={[{ required: true }]}><Input.TextArea rows={6} /></Form.Item>
          <Button type="primary" htmlType="submit">对比</Button>
        </Form>
        {result.map((x) => (
          <Card key={x.resume_id} size="small" style={{ marginTop: 12 }} title={`${x.name} · ${x.score} 分`}>
            <div>已匹配：{x.matched_skills.join("、") || "无"}</div>
            <div>缺失：{x.missing_skills.join("、") || "无"}</div>
            <div>{x.reason}</div>
          </Card>
        ))}
      </Modal>
    </div>
  );
}
