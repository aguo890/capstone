
import os 
import csv 
import json

# takes the IP from csv and converts it to dict
def read_csv_to_dictionary(filename):
    ip_dict = {}
    
    with open(filename, mode='r', newline='', encoding='utf-8') as csv_file:
        reader = csv.DictReader(csv_file)
        
        for row in reader:
            if not row or not row.get('IP'):
                continue
            
            ip_address = row['IP'].strip()
            
            # use IP as key, use Location if IP is empty
            name = row.get('IP', '').strip()
            service_tag = row.get('Location', '').strip()
            
            key = name if name else service_tag
            
            ip_dict[key] = ip_address
                
    return ip_dict

# parse json into dict 
def read_json_config(filename):
    with open(filename, 'r', encoding='utf-8') as json_file:
        config = json.load(json_file)
    return config

# combine the given csv and json to send to ansible 
def create_ansible_inventory(csv_filename, json_filename, output_path='./hosts'):
    
    # take IP addresses from CSV
    ip_dict = read_csv_to_dictionary(csv_filename)
    
    # take config from JSON
    config = read_json_config(json_filename)
    
    # extract ansible variables from config
    ansible_user = config.get('ansible_user', 'admin')
    ansible_ssh_key = config.get('ansible_ssh_private_key_file', '')
    environment = config.get('environment', 'development')
    
    # create inventory content
    inventory_content = f"# Ansible Inventory - Environment: {environment}\n"
    inventory_content += f"# Generated from: {csv_filename} and {json_filename}\n\n"
    
    inventory_content += f"[{environment}_servers]\n"
    
    # add each host with IP and ansible variables
    for hostname, ip in ip_dict.items():
        inventory_content += f'{ip} ansible_user="{ansible_user}" ansible_ssh_private_key_file="{ansible_ssh_key}"\n'
    
    # write to the file
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(inventory_content)
        print(f"Wrote inventory to {output_path}")
        print(f"Total hosts: {len(ip_dict)}")
        return True
    except PermissionError:
        print(f"Permission denied: Cannot write to {output_path}")
        print("Try writing to a different location or running with appropriate permissions")
        return False
    except Exception as e:
        print(f"Error writing file: {e}")
        return False

        
    #read in the IP from the csv. MAKE IT DICTIONARY 

    #assume you can pull 

    #transfer it to be able to be read for ansible 

    #create the file 

    #upload it to /etc/ansible/hosts 
    #Called "hosts"


if __name__ == "__main__":
    csv_file = 'Computing Lab Inventory  Sheet1.csv'
    json_file = 'config.json'
    
    print("=" * 60)
    print("Ansible Inventory Generator")
    print("=" * 60)
    
    print("\nCreating simple inventory...")
    try:
        create_ansible_inventory(csv_file, json_file, './hosts')
    except FileNotFoundError as e:
        print(f"Error: File not found - {e}")
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n" + "-" * 60)