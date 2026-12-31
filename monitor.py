
import json
import os
import urllib.request
from html.parser import HTMLParser

PAGE_URL = "https://www.sjc.sp.gov.br/servicos/educacao-e-cidadania/professores-contratados/"
STATE_FILE = "seen_links.json"


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.current_url = None
        self.current_text = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.current_url = dict(attrs).get("href")
            self.current_text = []

    def handle_data(self, data):
        if self.current_url:
            self.current_text.append(data.strip())

    def handle_endtag(self, tag):
        if tag == "a" and self.current_url:
            text = " ".join(x for x in self.current_text if x)
            if text and self.current_url:
                self.links.append({
                    "text": text,
                    "url": self.current_url
                })
            self.current_url = None
            self.current_text = []


def send_telegram(message):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = json.dumps({
        "chat_id": chat_id,
        "text": message,
        "disable_web_page_preview": True
    }).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"}
    )

    urllib.request.urlopen(request, timeout=20)


def main():
    request = urllib.request.Request(
        PAGE_URL,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        html = response.read().decode("utf-8", errors="replace")

    parser = LinkParser()
    parser.feed(html)

    current_links = {
        json.dumps(link, sort_keys=True)
        for link in parser.links
    }

    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as file:
            old_links = set(json.load(file))

        new_links = current_links - old_links

        if new_links:
            message = (
                "🚨 A página de Professores Contratados da "
                "Prefeitura de SJC teve novos links!\n\n"
                "Confira as novidades, especialmente possíveis "
                "convocações e atribuições de 2027:\n"
                + PAGE_URL
            )
            send_telegram(message)
            print(f"Foram encontrados {len(new_links)} novos links.")
        else:
            print("Nenhum link novo encontrado.")

    else:
        print("Primeira execução: registrando a situação inicial.")

    with open(STATE_FILE, "w", encoding="utf-8") as file:
        json.dump(sorted(current_links), file, ensure_ascii=False, indent=2)
            send_telegram("✅ Teste concluído! O bot de monitoramento da Prefeitura de SJC está conectado.")


if __name__ == "__main__":
    main()
