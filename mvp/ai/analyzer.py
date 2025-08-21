import os
from typing import List, Optional

from mvp.portfolio.parser import Position
from mvp.rules import Quote


def build_analysis_context(positions: List[Position], quotes: List[Quote]) -> str:

	lines = [
		"Portfolio Context:",
		"",
	]
	quote_map = {q.symbol.split(".")[-1]: q for q in quotes}
	for p in positions:
		sym_key = p.symbol.split(".")[-1]
		q = quote_map.get(sym_key)
		if not q:
			continue
		qty_str = f"{p.quantity:.2f}" if p.quantity is not None else "n/a"
		cost_str = f"{p.cost:.4f}" if p.cost is not None else "n/a"
		pl_pct = None
		if p.cost is not None and p.cost != 0:
			pl_pct = (q.close / p.cost - 1.0) * 100.0
		pl_str = f"{pl_pct:+.2f}%" if pl_pct is not None else "n/a"
		lines.append(
			f"- {p.symbol}: qty={qty_str}, cost={cost_str}, price={q.close:.4f}, day_change={q.change_pct:+.2f}%, P/L vs cost={pl_str}"
		)
	return "\n".join(lines)


def generate_portfolio_analysis(
	positions: List[Position], quotes: List[Quote], *,
	api_key: Optional[str] = None,
	model: Optional[str] = None,
	language: Optional[str] = None,
) -> Optional[str]:

	api_key = api_key or os.getenv("OPENAI_API_KEY")
	model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
	language = language or os.getenv("OPENAI_LANGUAGE", "zh")
	if not api_key:
		return None

	try:
		from openai import OpenAI  # type: ignore
	except Exception:
		return None

	client = OpenAI(api_key=api_key)
	context = build_analysis_context(positions, quotes)
	if str(language).lower().startswith("zh"):
		sys_prompt = (
			"你是一名严谨的中文投研分析师。要求：\n"
			"- 使用清晰、口语化、易懂的中文，避免术语堆砌。\n"
			"- 列出要点（使用有序或无序列表），优先给出操作建议与风险提示。\n"
			"- 建议需结合持仓成本、当日涨跌幅、盈亏比例与止盈/止损思路。\n"
			"- 不要预测短期涨跌；专注风险控制与决策框架。"
		)
		user_msg = (
			"请分析以下持仓与行情，给出5-10条可执行建议，尽量覆盖：\n"
			"1) 哪些仓位需要止盈/止损或减仓/加仓的理由\n"
			"2) 资金与仓位管理建议\n"
			"3) 需关注的异常或事件\n\n"
			f"数据：\n{context}"
		)
	else:
		sys_prompt = (
			"You are a disciplined portfolio analyst. Be concise, numbered bullets, no speculation. "
			"Emphasize risk management tied to cost basis and daily change."
		)
		user_msg = (
			f"Analyze the following positions and provide 5-10 actionable insights, including risk flags, take-profit/stop-loss, anomalies.\n\n{context}"
		)

	messages = [
		{"role": "system", "content": sys_prompt},
		{"role": "user", "content": user_msg},
	]

	resp = client.chat.completions.create(
		model=model,
		messages=messages,
		max_tokens=600,
		temperature=0.3,
	)
	choice = resp.choices[0]
	return choice.message.content if hasattr(choice, "message") else None


