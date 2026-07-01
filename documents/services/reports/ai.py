import os
from typing import Any, Dict

from django.conf import settings
from google import genai
from google.genai import types


class AIPerformanceReportService:
    """
    Service responsible for loading profiler logs and utilizing Google Gemini
    to generate an intelligent performance analysis report using a Map-Reduce flow.
    """

    def __init__(self):
        self.api_key = getattr(settings, "GEMINI_API_KEY", None)
        self.log_files = ["csv.log", "pandas.log", "openpyxlsx.log", "profiler.log"]
        self.base_dir = getattr(settings, "BASE_DIR", os.getcwd())
        self.reports_dir = os.path.join(self.base_dir, "ai_reports")
        os.makedirs(self.reports_dir, exist_ok=True)

    def _gather_logs_content(self) -> Dict[str, str]:
        """
        Scans for the specified log files and reads their contents.
        """
        logs_data = {}
        for filename in self.log_files:
            file_path = os.path.join(self.base_dir, filename)
            if os.path.exists(file_path):
                with open(file_path, "r", encoding="utf-8") as file:
                    content = file.read().strip()
                    if content:
                        logs_data[filename] = content

        return logs_data

    def generate_volume_report(self, volume_type: str) -> Dict[str, Any]:
        """
        Generates a report focused on either "low" or "high" volume.
        Reads the raw logs, calls Gemini, and saves the output.
        """
        logs_data = self._gather_logs_content()

        if not logs_data:
            return {
                "status": "skipped",
                "message": "Nenhum arquivo de log de performance foi encontrado. Operação ignorada para economizar tokens."
            }

        if not self.api_key:
            return {
                "status": "error",
                "message": "A variável 'api_key' não foi encontrada no arquivo .env."
            }

        client = genai.Client(api_key=self.api_key)

        logs_context = ""
        for filename, content in logs_data.items():
            logs_context += f"--- BEGIN {filename} ---\n{content}\n--- END {filename} ---\n\n"

        if volume_type == "low":
            focus = "O usuário executou carga LEVE (baixo volume), tipicamente de 40 a 300 contas."
            filename = "low_volume_report.md"

        else:
            focus = "O usuário executou carga PESADA (alto volume/stress), tipicamente de 1000 a 2000 contas."
            filename = "high_volume_report.md"

        prompt = (
            "Você é um engenheiro de software Sênior especializado em otimização de performance (Python/Django).\n"
            f"{focus}\n"
            "Abaixo estão os logs de profiling dos parsers CSV, Pandas e OpenPyXL.\n"
            "Sua tarefa é analisar EXCLUSIVAMENTE esse cenário de volume e gerar um relatório técnico Markdown.\n\n"
            "Foque em analisar:\n"
            "1. Tempo de execução (CPU vs I/O)\n"
            "2. Consumo de Memória e potenciais vazamentos (Memory Leaks)\n"
            "3. Eficiência nas Queries de Banco de Dados\n"
            "4. Qual deles se saiu melhor APENAS nesse cenário de volume específico.\n\n"
            f"Logs disponíveis:\n\n{logs_context}"
        )

        try:
            response = client.models.generate_content(
                model='gemini-2.5-pro',
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.2)
            )
            report_markdown = response.text

            # Save the report
            report_path = os.path.join(self.reports_dir, filename)
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report_markdown)

            return {
                "status": "success",
                "report": report_markdown,
                "saved_to": report_path
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Erro ao comunicar com a IA: {str(e)}"
            }

    def generate_comparison_report(self) -> Dict[str, Any]:
        """
        The "Reduce" phase. Opens low_volume_report.md and high_volume_report.md,
        and asks Gemini for a final architectural verdict.
        """
        if not self.api_key:
            return {
                "status": "error",
                "message": "A variável 'api_key' não foi encontrada no arquivo .env."
            }

        low_vol_path = os.path.join(self.reports_dir, "low_volume_report.md")
        high_vol_path = os.path.join(self.reports_dir, "high_volume_report.md")

        if not os.path.exists(low_vol_path) or not os.path.exists(high_vol_path):
            return {
                "status": "error",
                "message": "Para gerar o comparativo final, você precisa gerar primeiramente o relatório de baixo volume e o de alto volume."
            }

        with open(low_vol_path, "r", encoding="utf-8") as f:
            low_vol_report = f.read()

        with open(high_vol_path, "r", encoding="utf-8") as f:
            high_vol_report = f.read()

        client = genai.Client(api_key=self.api_key)

        prompt = (
            "Sou um Engenheiro de Software desenhando uma arquitetura de importação de planilhas.\n"
            "Abaixo estão duas análises de performance do meu sistema geradas por outra IA: uma cobrindo 'Baixo Volume' e outra cobrindo 'Alto Volume de Stress'.\n"
            "As bibliotecas avaliadas foram CSV Nativo, Pandas e OpenPyXL.\n\n"
            "Sua Tarefa (Veredito Definitivo):\n"
            "Cruze as informações de ambos os cenários e escreva um Veredito Final Arquitetural em formato Markdown.\n"
            "Determine qual ferramenta eu devo adotar como padrão no meu sistema para garantir estabilidade, baixo uso de RAM e boa performance a longo prazo, pesando prós e contras.\n\n"
            f"--- RELATÓRIO DE BAIXO VOLUME ---\n{low_vol_report}\n\n"
            f"--- RELATÓRIO DE ALTO VOLUME ---\n{high_vol_report}\n"
        )

        try:
            response = client.models.generate_content(
                model='gemini-2.5-pro',
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.2)
            )
            final_verdict = response.text

            # Save the verdict
            verdict_path = os.path.join(self.reports_dir, "final_verdict.md")
            with open(verdict_path, "w", encoding="utf-8") as f:
                f.write(final_verdict)

            return {
                "status": "success",
                "report": final_verdict,
                "saved_to": verdict_path
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Erro ao gerar veredito comparativo: {str(e)}"
            }
