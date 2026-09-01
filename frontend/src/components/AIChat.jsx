import { useState, useRef, useEffect } from "react";
import {
  Card,
  CardContent,
  Typography,
  TextField,
  Button,
  Box,
  Avatar,
  Stack,
} from "@mui/material";

function AIChat({ sendMessage }) {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);

  const [messages, setMessages] = useState([
    {
      sender: "ai",
      text: "👋 Hello! I'm your AI Project Assistant.\n\nAsk me anything about your project.",
    },
  ]);

  const messagesEndRef = useRef(null);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  };

  const handleSend = async () => {
    if (!question.trim()) return;

    const userMessage = question;

    setMessages((prev) => [
      ...prev,
      {
        sender: "user",
        text: userMessage,
      },
    ]);

    setQuestion("");
    setLoading(true);

    try {
      const reply = await sendMessage(userMessage);

      setMessages((prev) => [
        ...prev,
        {
          sender: "ai",
          text: reply,
        },
      ]);
    } catch (error) {
      console.error(error);

      setMessages((prev) => [
        ...prev,
        {
          sender: "ai",
          text: "❌ Something went wrong while contacting the AI.",
        },
      ]);
    }

    setLoading(false);
  };

  const handleKeyDown = (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      handleSend();
    }
  };

  return (
    <Card sx={{ mt: 5, mb: 5 }}>
      <CardContent>

        <Typography variant="h5" gutterBottom>
          🤖 AI Project Assistant
        </Typography>

        <Box
          sx={{
            height: 450,
            overflowY: "auto",
            p: 2,
            border: "1px solid #ddd",
            borderRadius: 2,
            bgcolor: "#fafafa",
            mb: 3,
          }}
        >
          {messages.map((msg, index) => (
            <Stack
              key={index}
              direction="row"
              spacing={2}
              justifyContent={
                msg.sender === "user"
                  ? "flex-end"
                  : "flex-start"
              }
              sx={{ mb: 2 }}
            >
              {msg.sender === "ai" && (
                <Avatar>
                  🤖
                </Avatar>
              )}

              <Box
                sx={{
                  maxWidth: "75%",
                  p: 2,
                  borderRadius: 3,
                  bgcolor:
                    msg.sender === "user"
                      ? "primary.main"
                      : "#eeeeee",
                  color:
                    msg.sender === "user"
                      ? "white"
                      : "black",
                  whiteSpace: "pre-wrap",
                }}
              >
                {msg.text}
              </Box>

              {msg.sender === "user" && (
                <Avatar>
                  👤
                </Avatar>
              )}
            </Stack>
          ))}

          {loading && (
            <Stack direction="row" spacing={2}>
              <Avatar>
                🤖
              </Avatar>

              <Box
                sx={{
                  p: 2,
                  bgcolor: "#eeeeee",
                  borderRadius: 3,
                }}
              >
                AI is thinking...
              </Box>
            </Stack>
          )}

          <div ref={messagesEndRef} />
        </Box>

        <TextField
          fullWidth
          multiline
          minRows={3}
          maxRows={6}
          label="Ask anything about your project..."
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={handleKeyDown}
        />

        <Button
          variant="contained"
          fullWidth
          sx={{ mt: 2 }}
          onClick={handleSend}
          disabled={loading}
        >
          {loading ? "Thinking..." : "Send"}
        </Button>

      </CardContent>
    </Card>
  );
}

export default AIChat;