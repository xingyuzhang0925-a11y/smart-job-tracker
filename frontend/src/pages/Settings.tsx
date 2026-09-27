import { Button, Card, Form, Input, InputNumber, Upload, message } from "antd";
import { useEffect, useState } from "react";
import api from "../api";
import { useAuth } from "../auth";

export default function Settings() {
  const { user, refresh } = useAuth();
  const [llm, setLlm] = useState(false);
  useEffect(() => {
    api.get("/ai/status").then((r) => setLlm(r.data.llm_enabled));
  }, []);

  return (
    <div>
      <div className="page-title">
        <div>
          <h2>设置</h2>
          <p>个人资料、密码、导入导出与模型说明</p>
        </div>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
        <Card title="个人资料">
          <Form
            layout="vertical"
            initialValues={user || {}}
            key={user?.id}
            onFinish={async (v) => {
              await api.put("/auth/me", v);
              await refresh();
              message.success("已保存");
            }}
          >
            <Form.Item name="display_name" label="显示名"><Input /></Form.Item>
            <Form.Item name="email" label="邮箱"><Input /></Form.Item>
            <Form.Item name="target_role" label="目标岗位"><Input /></Form.Item>
            <Form.Item name="target_city" label="目标城市"><Input /></Form.Item>
            <Form.Item name="expected_salary" label="期望薪资（元/月）"><InputNumber style={{ width: "100%" }} /></Form.Item>
            <Button type="primary" htmlType="submit">保存资料</Button>
          </Form>
        </Card>
        <Card title="修改密码">
          <Form layout="vertical" onFinish={async (v) => {
            try {
              await api.post("/auth/password", v);
              message.success("密码已更新");
            } catch (e: any) {
              message.error(e.response?.data?.detail || "修改失败");
            }
          }}>
            <Form.Item name="old_password" label="原密码" rules={[{ required: true }]}><Input.Password /></Form.Item>
            <Form.Item name="new_password" label="新密码" rules={[{ required: true, min: 6 }]}><Input.Password /></Form.Item>
            <Button type="primary" htmlType="submit">更新密码</Button>
          </Form>
        </Card>
        <Card title="导入历史投递">
          <p>支持 CSV / Excel，表头可用：company, position, city, source, industry, status, notes, applied_at；中文表头「公司、岗位、城市、渠道、状态」也可以。</p>
          <Upload
            showUploadList={false}
            customRequest={async ({ file, onSuccess }) => {
              const fd = new FormData();
              fd.append("file", file as File);
              const { data } = await api.post("/applications/import", fd);
              message.success(`导入 ${data.imported} 条`);
              onSuccess?.({});
            }}
          >
            <Button>选择文件导入</Button>
          </Upload>
          <div style={{ marginTop: 12 }}>
            <Button onClick={async () => download("csv")}>导出 CSV</Button>
            <Button style={{ marginLeft: 8 }} onClick={async () => download("xlsx")}>导出 Excel</Button>
          </div>
        </Card>
        <Card title="大模型配置">
          <p>当前：{llm ? "已启用 LLM" : "未配置 Key，系统使用规则引擎兜底，功能都可用。"}</p>
          <p>如需启用更准确的解析和文案，在服务器 `backend/.env` 或 Docker 环境变量中设置：</p>
          <pre>{`LLM_API_KEY=你的密钥
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat`}</pre>
        </Card>
      </div>
    </div>
  );
}

async function download(fmt: string) {
  const res = await api.get(`/applications/export?fmt=${fmt}`, { responseType: "blob" });
  const url = URL.createObjectURL(res.data);
  const a = document.createElement("a");
  a.href = url;
  a.download = fmt === "xlsx" ? "applications.xlsx" : "applications.csv";
  a.click();
  URL.revokeObjectURL(url);
}
