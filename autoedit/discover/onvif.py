"""ONVIF WS-Discovery probe. Read-only; no Get/Set device commands."""

from __future__ import annotations

import socket
import uuid

from .common import finding

_PROBE = """<?xml version="1.0" encoding="UTF-8"?>
<e:Envelope xmlns:e="http://www.w3.org/2003/05/soap-envelope"
            xmlns:w="http://schemas.xmlsoap.org/ws/2004/08/addressing"
            xmlns:d="http://schemas.xmlsoap.org/ws/2005/04/discovery"
            xmlns:dn="http://www.onvif.org/ver10/network/wsdl">
  <e:Header>
    <w:MessageID>uuid:{mid}</w:MessageID>
    <w:To>urn:schemas-xmlsoap-org:ws:2005:04:discovery</w:To>
    <w:Action>http://schemas.xmlsoap.org/ws/2005/04/discovery/Probe</w:Action>
  </e:Header>
  <e:Body>
    <d:Probe><d:Types>dn:NetworkVideoTransmitter</d:Types></d:Probe>
  </e:Body>
</e:Envelope>
"""


def discover_onvif(timeout: float = 1.5) -> list[dict]:
    found = []
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    try:
        sock.settimeout(timeout)
        payload = _PROBE.format(mid=uuid.uuid4()).encode("utf-8")
        sock.sendto(payload, ("239.255.255.250", 3702))
        while True:
            try:
                data, addr = sock.recvfrom(8192)
            except socket.timeout:
                break
            text = data.decode("utf-8", "replace")
            xaddr = _extract(text, "XAddrs")
            scopes = _extract(text, "Scopes")
            found.append(finding(
                "network_device",
                _name_from_scopes(scopes) or addr[0],
                protocol="onvif",
                discovery="onvif",
                address=addr[0],
                xaddrs=xaddr,
                scopes=scopes,
            ))
    except OSError:
        return []
    finally:
        sock.close()
    return found


def _extract(xml: str, tag: str) -> str | None:
    start = xml.find(f"{tag}>")
    if start < 0:
        start = xml.find(f"{tag} ")
        if start < 0:
            return None
        start = xml.find(">", start)
        if start < 0:
            return None
        start += 1
    else:
        start += len(tag) + 1
    end = xml.find("<", start)
    if end < 0:
        return xml[start:].strip() or None
    return xml[start:end].strip() or None


def _name_from_scopes(scopes: str | None) -> str | None:
    if not scopes:
        return None
    for part in scopes.split():
        if "/name/" in part:
            return part.rsplit("/", 1)[-1]
        if "/hardware/" in part:
            return part.rsplit("/", 1)[-1]
    return None
