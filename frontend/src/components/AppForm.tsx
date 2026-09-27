import { Button, DatePicker, Form, Input, InputNumber, Select, message } from "antd";
import dayjs from "dayjs";
import { useEffect, useState } from "react";
import api from "../api";
import type { Application, Resume, StatusItem } from "../types";

export default function AppForm({ initial, onOk }: { initial?: Partial<Application>; onOk?: (id?: number) => void }) {
  const [form] = Form.useForm();
  const [meta, setMeta] = useState<any>({ statuses: [], sources: [], job_types: [], cities: [] });
  const [resumes, setResumes] = useState<Resume[]>([]);

  useEffect(() => {
    api.get("/meta").then((r) => setMeta(r.data));
    api.get("/resumes").then((r) => setResumes(r.data));
    if (initial) {
      form.setFieldsValue({
        ...initial,
        applied_at: initial.applied_at ? dayjs(initial.applied_at) : undefined,
        interview_at: initial.interview_at ? dayjs(initial.interview_at) : undefined,
        next_follow_up: initial.next_follow_up ? dayjs(initial.next_follow_up) : undefined,
      });
    }
  }, [initial]);

  return (
    <Form
      form={form}
      layout="vertical"
      initialValues={{ status: "wishlist", source: "BOSS直聘", job_type: "全职", priority: 3 }}
      onFinish={async (v) => {
        const payload = {
          ...v,
          applied_at: v.applied_at ? v.applied_at.toISOString() : null,
          interview_at: v.interview_at ? v.interview_at.toISOString() : null,
          next_follow_up: v.next_follow_up ? v.next_follow_up.toISOString() : null,
        };
        try {
          if (initial?.id) {
            await api.put(`/applications/${initial.id}`, payload);
            message.success("已保存");
            onOk?.(initial.id);
          } else {
            const { data } = await api.post("/applications", payload);
            message.success("已创建");
            onOk?.(data.id);
          }
        } catch (e: any) {
          message.error(e.response?.data?.detail || "保存失败");
        }
      }}
    >
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
        <Form.Item name="company" label="公司" rules={[{ required: true }]}><Input /></Form.Item>
        <Form.Item name="position" label="岗位" rules={[{ required: true }]}><Input /></Form.Item>
        <Form.Item name="city" label="城市"><Select allowClear options={meta.cities.map((x: string) => ({ value: x, label: x }))} /></Form.Item>
        <Form.Item name="source" label="渠道"><Select options={meta.sources.map((x: string) => ({ value: x, label: x }))} /></Form.Item>
        <Form.Item name="industry" label="行业"><Input /></Form.Item>
        <Form.Item name="job_type" label="岗位类型"><Select options={meta.job_types.map((x: string) => ({ value: x, label: x }))} /></Form.Item>
        <Form.Item name="salary_min" label="薪资下限（元/月）"><InputNumber style={{ width: "100%" }} /></Form.Item>
        <Form.Item name="salary_max" label="薪资上限（元/月）"><InputNumber style={{ width: "100%" }} /></Form.Item>
        <Form.Item name="salary_offer" label="Offer 薪资"><InputNumber style={{ width: "100%" }} /></Form.Item>
        <Form.Item name="status" label="状态"><Select options={meta.statuses.map((x: StatusItem) => ({ value: x.value, label: x.label }))} /></Form.Item>
        <Form.Item name="priority" label="优先级 1-5"><InputNumber min={1} max={5} style={{ width: "100%" }} /></Form.Item>
        <Form.Item name="resume_id" label="使用简历"><Select allowClear options={resumes.map((r) => ({ value: r.id, label: `${r.name}（${r.version_tag}）` }))} /></Form.Item>
        <Form.Item name="applied_at" label="投递时间"><DatePicker showTime style={{ width: "100%" }} /></Form.Item>
        <Form.Item name="interview_at" label="面试时间"><DatePicker showTime style={{ width: "100%" }} /></Form.Item>
        <Form.Item name="next_follow_up" label="下次跟进"><DatePicker showTime style={{ width: "100%" }} /></Form.Item>
        <Form.Item name="jd_url" label="岗位链接"><Input /></Form.Item>
      </div>
      <Form.Item name="jd_text" label="JD 原文"><Input.TextArea rows={5} /></Form.Item>
      <Form.Item name="notes" label="备注"><Input.TextArea rows={3} /></Form.Item>
      <Button type="primary" htmlType="submit">保存</Button>
    </Form>
  );
}
