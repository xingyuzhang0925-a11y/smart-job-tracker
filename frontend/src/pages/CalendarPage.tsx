import { Badge, Calendar, Card, List } from "antd";
import type { Dayjs } from "dayjs";
import dayjs from "dayjs";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api";

export default function CalendarPage() {
  const nav = useNavigate();
  const [items, setItems] = useState<any[]>([]);
  const [selected, setSelected] = useState(dayjs());

  useEffect(() => {
    api.get("/reminders/todos").then((r) => setItems(r.data.calendar || []));
  }, []);

  const onDay = (d: Dayjs) => items.filter((x) => {
    const a = x.interview_at ? dayjs(x.interview_at).isSame(d, "day") : false;
    const b = x.next_follow_up ? dayjs(x.next_follow_up).isSame(d, "day") : false;
    return a || b;
  });

  return (
    <div>
      <div className="page-title">
        <div>
          <h2>面试日历</h2>
          <p>查看笔试、面试和跟进日期</p>
        </div>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1.4fr .6fr", gap: 16 }}>
        <Card>
          <Calendar
            onSelect={setSelected}
            cellRender={(d) => {
              const hits = onDay(d);
              return hits.length ? <Badge color="blue" text={`${hits.length} 件事`} /> : null;
            }}
          />
        </Card>
        <Card title={selected.format("YYYY-MM-DD")}>
          <List
            dataSource={onDay(selected)}
            locale={{ emptyText: "这一天没有安排" }}
            renderItem={(item) => (
              <List.Item style={{ cursor: "pointer" }} onClick={() => nav(`/applications/${item.id}`)}>
                {item.company} · {item.position}
              </List.Item>
            )}
          />
        </Card>
      </div>
    </div>
  );
}
