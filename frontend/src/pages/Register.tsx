import { Button, Form, Input, message } from "antd";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

export default function Register() {
  const { register } = useAuth();
  const nav = useNavigate();

  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <h1>创建账号</h1>
        <div className="sub">数据按账号隔离，可随时导入已有投递记录</div>
        <Form
          layout="vertical"
          onFinish={async (v) => {
            try {
              await register(v);
              nav("/");
            } catch (e: any) {
              message.error(e.response?.data?.detail || "注册失败");
            }
          }}
        >
          <Form.Item name="username" label="用户名" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="email" label="邮箱" rules={[{ required: true, type: "email" }]}>
            <Input />
          </Form.Item>
          <Form.Item name="display_name" label="显示名">
            <Input />
          </Form.Item>
          <Form.Item name="password" label="密码" rules={[{ required: true, min: 6 }]}>
            <Input.Password />
          </Form.Item>
          <Button type="primary" htmlType="submit" block>
            注册并进入
          </Button>
        </Form>
        <div style={{ marginTop: 16 }}>
          已有账号？<Link to="/login">去登录</Link>
        </div>
      </div>
    </div>
  );
}
