#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Mail: tongdongdong@outlook.com

import sys, os, json, requests, time, base64, shutil, random, traceback

from dns.qCloud import QcloudApiv3 # QcloudApiv3 DNSPod 的 API 更新了 By github@z0z0r4
from dns.aliyun import AliApi
from dns.huawei import HuaWeiApi


def load_env_json(name, required=False, default=None):
    """Load and parse a JSON value from an environment variable.

    - If the variable is missing or empty and `required` is True, exits with an explanatory message.
    - If the variable is missing/empty and `required` is False, returns `default`.
    - If the variable contains invalid JSON, prints an error and exits.
    """
    val = os.environ.get(name)
    if val is None or str(val).strip() == "":
        if required:
            print(f"ERROR: Environment variable {name} is missing or empty. Please set the secret {name}.")
            sys.exit(1)
        return default
    try:
        return json.loads(val)
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON in environment variable {name}: {e}")
        sys.exit(1)


# Required configuration (must be provided via secrets.CONFIG)
config = load_env_json("CONFIG", required=True)
# DOMAINS and PROVIDER may be omitted; default to empty structures
DOMAINS = load_env_json("DOMAINS", required=False, default={})
# 获取服务商信息
provider_data = load_env_json("PROVIDER", required=False, default=[])

#CM:移动 CU:联通 CT:电信  AB:境外 DEF:默认
#修改需要更改的dnspod域名和子域名


def get_optimization_ip():
    try:
        headers = {'Content-Type': 'application/json'}
        data = {"key": config.get("key"), "type": iptype}
        provider = [item for item in provider_data if item.get('id') == config.get("data_server")]
        if not provider:
            print("CHANGE OPTIMIZATION IP ERROR: provider not found for data_server id")
            return None
        provider = provider[0]
        response = requests.post(provider['get_ip_url'], json=data, headers=headers)
        if response.status_code == 200:
            return response.json()
        else:
            print("CHANGE OPTIMIZATION IP ERROR: REQUEST STATUS CODE IS NOT 200")
            return None
    except Exception as e:
        print("CHANGE OPTIMIZATION IP ERROR: " + str(e))
        return None


def changeDNS(line, s_info, c_info, domain, sub_domain, cloud):
    global config
    if iptype == 'v6':
        recordType = "AAAA"
    else:
        recordType = "A"

    lines = {"CM": "移动", "CU": "联通", "CT": "电信", "AB": "境外", "DEF": "默认"}
    line = lines[line]

    try:
        create_num = config.get("affect_num", 1) - len(s_info)
        if create_num == 0:
            for info in list(s_info):
                if len(c_info) == 0:
                    break
                cf_ip = c_info.pop(random.randint(0, len(c_info)-1))["ip"]
                if cf_ip in str(s_info):
                    continue
                ret = cloud.change_record(domain, info["recordId"], sub_domain, cf_ip, recordType, line, config.get("ttl"))
                if (config.get("dns_server") != 1 or ret.get("code") == 0):
                    print("CHANGE DNS SUCCESS: ----Time: " + str(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())) + "----DOMAIN: " + domain + "----SUBDOMAIN: " + sub_domain + "----RECORDLINE:[...]")
                else:
                    print("CHANGE DNS ERROR: ----Time: " + str(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())) + "----DOMAIN: " + domain + "----SUBDOMAIN: " + sub_domain + "----RECORDLINE: [...]")
        elif create_num > 0:
            for i in range(create_num):
                if len(c_info) == 0:
                    break
                cf_ip = c_info.pop(random.randint(0, len(c_info)-1))["ip"]
                if cf_ip in str(s_info):
                    continue
                ret = cloud.create_record(domain, sub_domain, cf_ip, recordType, line, config.get("ttl"))
                if (config.get("dns_server") != 1 or ret.get("code") == 0):
                    print("CREATE DNS SUCCESS: ----Time: " + str(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())) + "----DOMAIN: " + domain + "----SUBDOMAIN: " + sub_domain + "----RECORDLINE:[...]")
                else:
                    print("CREATE DNS ERROR: ----Time: " + str(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())) + "----DOMAIN: " + domain + "----SUBDOMAIN: " + sub_domain + "----RECORDLINE: [...]")
        else:
            for info in list(s_info):
                if create_num == 0 or len(c_info) == 0:
                    break
                cf_ip = c_info.pop(random.randint(0, len(c_info)-1))["ip"]
                if cf_ip in str(s_info):
                    create_num += 1
                    continue
                ret = cloud.change_record(domain, info["recordId"], sub_domain, cf_ip, recordType, line, config.get("ttl"))
                if (config.get("dns_server") != 1 or ret.get("code") == 0):
                    print("CHANGE DNS SUCCESS: ----Time: " + str(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())) + "----DOMAIN: " + domain + "----SUBDOMAIN: " + sub_domain + "----RECORDLINE:[...]")
                else:
                    print("CHANGE DNS ERROR: ----Time: " + str(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())) + "----DOMAIN: " + domain + "----SUBDOMAIN: " + sub_domain + "----RECORDLINE: [...]")
                create_num += 1
    except Exception as e:
            print("CHANGE DNS ERROR: ----Time: " + str(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())) + "----MESSAGE: " + str(e))
            traceback.print_exc()


def main(cloud):
    global config
    if iptype == 'v6':
        recordType = "AAAA"
    else:
        recordType = "A"
    if len(DOMAINS) > 0:
        try:
            cfips = get_optimization_ip()
            if cfips == None or cfips.get("code") != 200:
                print("GET CLOUDFLARE IP ERROR: ----Time: " + str(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())))
                return
            cf_cmips = cfips["info"].get("CM", [])
            cf_cuips = cfips["info"].get("CU", [])
            cf_ctips = cfips["info"].get("CT", [])
            for domain, sub_domains in DOMAINS.items():
                for sub_domain, lines in sub_domains.items():
                    temp_cf_cmips = cf_cmips.copy()
                    temp_cf_cuips = cf_cuips.copy()
                    temp_cf_ctips = cf_ctips.copy()
                    temp_cf_abips = cf_ctips.copy()
                    temp_cf_defips = cf_ctips.copy()
                    if config.get("dns_server") == 1:
                        ret = cloud.get_record(domain, 20, sub_domain, "CNAME")
                        if ret.get("code") == 0:
                            for record in ret["data"].get("records", []):
                                if record["line"] in ("移动", "联通", "电信"):
                                    retMsg = cloud.del_record(domain, record["id"])
                                    if(retMsg.get("code") == 0):
                                        print("DELETE DNS SUCCESS: ----Time: "  + str(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())) + "----DOMAIN: " + domain + "----SUBDOMAIN: " + sub_domain)
                                    else:
                                        print("DELETE DNS ERROR: ----Time: "  + str(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())) + "----DOMAIN: " + domain + "----SUBDOMAIN: " + sub_domain)
                    ret = cloud.get_record(domain, 100, sub_domain, recordType)
                    if config.get("dns_server") != 1 or ret.get("code") == 0 :
                        if config.get("dns_server") == 1 and "Free" in ret.get("data", {}).get("domain", {}).get("grade", "") and config.get("affect_num", 1) > 2:
                            config["affect_num"] = 2
                        cm_info = []
                        cu_info = []
                        ct_info = []
                        ab_info = []
                        def_info = []
                        for record in ret.get("data", {}).get("records", []):
                            info = {}
                            info["recordId"] = record.get("id")
                            info["value"] = record.get("value")
                            if record.get("line") == "移动":
                                cm_info.append(info)
                            elif record.get("line") == "联通":
                                cu_info.append(info)
                            elif record.get("line") == "电信":
                                ct_info.append(info)
                            elif record.get("line") == "境外":
                                ab_info.append(info)
                            elif record.get("line") == "默认":
                                def_info.append(info)
                        for line in lines:
                            if line == "CM":
                                changeDNS("CM", cm_info, temp_cf_cmips, domain, sub_domain, cloud)
                            elif line == "CU":
                                changeDNS("CU", cu_info, temp_cf_cuips, domain, sub_domain, cloud)
                            elif line == "CT":
                                changeDNS("CT", ct_info, temp_cf_ctips, domain, sub_domain, cloud)
                            elif line == "AB":
                                changeDNS("AB", ab_info, temp_cf_abips, domain, sub_domain, cloud)
                            elif line == "DEF":
                                changeDNS("DEF", def_info, temp_cf_defips, domain, sub_domain, cloud)
        except Exception as e:
            traceback.print_exc()
            print("CHANGE DNS ERROR: ----Time: " + str(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())) + "----MESSAGE: " + str(e))


if __name__ == '__main__':
    if config.get("dns_server") == 1:
        cloud = QcloudApiv3(config.get("secretid"), config.get("secretkey"))
    elif config.get("dns_server") == 2:
        cloud = AliApi(config.get("secretid"), config.get("secretkey"), config.get("region_ali"))
    elif config.get("dns_server") == 3:
        cloud = HuaWeiApi(config.get("secretid"), config.get("secretkey"), config.get("region_hw"))
    else:
        cloud = None
    if config.get("ipv4") == "on":
        iptype = "v4"
        if cloud:
            main(cloud)
    if config.get("ipv6") == "on":
        iptype = "v6"
        if cloud:
            main(cloud)
