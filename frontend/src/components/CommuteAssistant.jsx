import React, { useEffect, useRef, useState } from 'react';
import { Badge, Button, Form, Spinner } from 'react-bootstrap';
import { Bot, Send, Sparkles } from 'lucide-react';
import { askCommuteAI } from '../api/client';

const QUICK_QUESTIONS = [
  'When is the best time to leave in IST?',
  'How much time and distance will this trip take?',
  'Is this live GPS traffic or simulated data?',
  'Why is the recommended route safer right now?',
];

export default function CommuteAssistant({ simData }) {
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'Hi! I’m Varion, your live Bengaluru commute buddy. I automatically read your IST clock, trip distance, travel times, weather, and traffic advisories. Ask me anything!',
    },
  ]);
  const [loading, setLoading] = useState(false);
  const [streamingText, setStreamingText] = useState('');
  const [aiSource, setAiSource] = useState('deterministic_fallback');
  const chatEndRef = useRef(null);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streamingText]);

  const revealResponseSmoothly = (fullText) => {
    const words = fullText.split(' ');
    let idx = 0;
    setStreamingText('');
    const interval = setInterval(() => {
      idx += 2;
      if (idx >= words.length) {
        clearInterval(interval);
        setStreamingText('');
        setMessages((prev) => [...prev, { role: 'assistant', text: fullText }]);
      } else {
        setStreamingText(words.slice(0, idx).join(' '));
      }
    }, 28);
  };

  const sendQuestion = async (qText) => {
    const trimmed = qText.trim();
    if (!trimmed || !simData || loading || streamingText) return;

    const updatedHistory = [...messages, { role: 'user', text: trimmed }];
    setMessages(updatedHistory);
    setQuestion('');
    setLoading(true);

    try {
      const res = await askCommuteAI(trimmed, simData, updatedHistory.slice(-6));
      setAiSource(res.reasoning_source || 'deterministic_fallback');
      setLoading(false);
      revealResponseSmoothly(res.answer);
    } catch (err) {
      setLoading(false);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: `Could not reach AI assistant: ${err.message}`,
        },
      ]);
    }
  };

  return (
    <div id="varion-ai-chat" className="cc-card p-3 p-md-4">
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
        <div className="d-flex align-items-center gap-2">
          <Bot size={18} className="text-accent-cc" />
          <h6 className="mb-0 fw-bold text-heading-cc">Chat with Varion</h6>
        </div>
        <div className="d-flex align-items-center gap-2 flex-wrap">
          <Badge bg="" className="zone-pill d-flex align-items-center gap-1 px-2 py-1">
            <Sparkles size={11} />{' '}
            {aiSource === 'gemini' ? 'Gemini AI Active' : 'Offline Deterministic Mode'}
          </Badge>
        </div>
      </div>

      {/* Quick-Ask Chips */}
      <div className="d-flex flex-wrap gap-2 mb-3">
        {QUICK_QUESTIONS.map((q) => (
          <button
            key={q}
            type="button"
            disabled={!simData || loading || Boolean(streamingText)}
            onClick={() => sendQuestion(q)}
            className="btn btn-sm btn-cc-outline"
            style={{ fontSize: '0.74rem', padding: '0.28rem 0.65rem' }}
          >
            {q}
          </button>
        ))}
      </div>

      {/* Chat History */}
      <div
        className="cc-subcard p-3 mb-3 d-flex flex-column gap-2"
        style={{ maxHeight: '250px', overflowY: 'auto' }}
      >
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`p-2 px-3 rounded-3 ${
              msg.role === 'user' ? 'align-self-end' : 'align-self-start'
            }`}
            style={{
              maxWidth: '88%',
              background:
                msg.role === 'user'
                  ? 'var(--accent-gradient)'
                  : 'var(--bg-surface-elevated)',
              color: msg.role === 'user' ? '#ffffff' : 'var(--text-primary)',
              border: msg.role === 'user' ? 'none' : '1px solid var(--border-subtle)',
              fontSize: '0.84rem',
              lineHeight: 1.5,
            }}
          >
            {msg.text}
          </div>
        ))}

        {streamingText && (
          <div
            className="p-2 px-3 rounded-3 align-self-start"
            style={{
              maxWidth: '88%',
              background: 'var(--bg-surface-elevated)',
              color: 'var(--text-primary)',
              border: '1px solid var(--border-subtle)',
              fontSize: '0.84rem',
              lineHeight: 1.5,
            }}
          >
            {streamingText}
            <span className="opacity-50"> ▌</span>
          </div>
        )}

        {loading && (
          <div className="d-flex align-items-center gap-2 text-muted-cc small">
            <Spinner size="sm" animation="border" /> Checking your IST schedule and traffic...
          </div>
        )}
        <div ref={chatEndRef} />
      </div>

      <Form
        onSubmit={(e) => {
          e.preventDefault();
          sendQuestion(question);
        }}
        className="d-flex gap-2"
      >
        <Form.Control
          id="varion-chat-input"
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask anything: 'What if I leave now?' or 'How far is it?'..."
          disabled={!simData || loading || Boolean(streamingText)}
        />
        <Button
          type="submit"
          className="btn-cc-primary d-flex align-items-center gap-1 px-3"
          disabled={!simData || loading || Boolean(streamingText) || !question.trim()}
        >
          <Send size={15} /> Ask
        </Button>
      </Form>
    </div>
  );
}
