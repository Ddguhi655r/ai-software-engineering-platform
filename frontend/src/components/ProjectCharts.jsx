import {
  Card,
  CardContent,
  Typography,
} from "@mui/material";

import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
} from "recharts";

function ProjectCharts({ dashboard }) {

  const taskData = [
    {
      name: "Completed",
      value: dashboard.completed,
    },
    {
      name: "In Progress",
      value: dashboard.in_progress,
    },
    {
      name: "To Do",
      value: dashboard.todo,
    },
  ];

  const progressData = [
    {
      name: "Progress",
      value: dashboard.progress,
    },
    {
      name: "Remaining",
      value: 100 - dashboard.progress,
    },
  ];

  const COLORS = [
    "#4CAF50",
    "#2196F3",
    "#FF9800",
  ];

  return (
    <Card sx={{ mt: 4, mb: 5 }}>
      <CardContent>

        <Typography variant="h5" gutterBottom>
          Project Analytics
        </Typography>

        <div
          style={{
            display: "flex",
            gap: "40px",
            flexWrap: "wrap",
            justifyContent: "space-around",
          }}
        >

          <div
            style={{
              width: 400,
              height: 300,
            }}
          >
            <Typography align="center">
              Task Distribution
            </Typography>

            <ResponsiveContainer>
              <PieChart>

                <Pie
                  data={taskData}
                  dataKey="value"
                  outerRadius={100}
                  label
                >
                  {taskData.map((entry, index) => (
                    <Cell
                      key={index}
                      fill={COLORS[index % COLORS.length]}
                    />
                  ))}
                </Pie>

                <Tooltip />

              </PieChart>
            </ResponsiveContainer>
          </div>

          <div
            style={{
              width: 400,
              height: 300,
            }}
          >
            <Typography align="center">
              Project Progress
            </Typography>

            <ResponsiveContainer>

              <BarChart data={progressData}>

                <CartesianGrid strokeDasharray="3 3" />

                <XAxis dataKey="name" />

                <YAxis />

                <Tooltip />

                <Bar dataKey="value" />

              </BarChart>

            </ResponsiveContainer>

          </div>

        </div>

      </CardContent>
    </Card>
  );
}

export default ProjectCharts;