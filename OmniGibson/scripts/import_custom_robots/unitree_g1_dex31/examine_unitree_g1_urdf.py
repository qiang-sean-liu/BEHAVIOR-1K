#!/usr/bin/env python3
"""
Script to examine Unitree G1 URDF structure and help configure the robot class.

This script parses the URDF file and extracts:
- Link names
- Joint names
- Joint types
- Arm/leg structure
- Hand/finger structure (3-finger dexterous hand)
- End-effector links
"""

import xml.etree.ElementTree as ET
import sys
import os
from collections import defaultdict


def parse_urdf(urdf_path):
    """Parse URDF file and extract structure information."""
    if not os.path.exists(urdf_path):
        print(f"ERROR: URDF file not found: {urdf_path}")
        return None
    
    tree = ET.parse(urdf_path)
    root = tree.getroot()
    
    # Extract links
    links = {}
    for link in root.findall('link'):
        link_name = link.get('name')
        links[link_name] = {
            'visual': len(link.findall('visual')) > 0,
            'collision': len(link.findall('collision')) > 0,
            'inertial': len(link.findall('inertial')) > 0,
        }
    
    # Extract joints
    joints = {}
    joint_hierarchy = defaultdict(list)  # parent -> [children]
    for joint in root.findall('joint'):
        joint_name = joint.get('name')
        joint_type = joint.get('type')
        parent = joint.find('parent')
        child = joint.find('child')
        
        if parent is not None and child is not None:
            parent_name = parent.get('link')
            child_name = child.get('link')
            joints[joint_name] = {
                'type': joint_type,
                'parent': parent_name,
                'child': child_name,
            }
            joint_hierarchy[parent_name].append((joint_name, child_name))
    
    # Find root link (link that is never a child)
    all_children = set()
    for joint_info in joints.values():
        all_children.add(joint_info['child'])
    
    root_links = [link for link in links.keys() if link not in all_children]
    
    return {
        'links': links,
        'joints': joints,
        'joint_hierarchy': dict(joint_hierarchy),
        'root_links': root_links,
    }


def identify_arms_legs(urdf_data):
    """Try to identify arm and leg structures from link/joint names."""
    links = urdf_data['links']
    joints = urdf_data['joints']
    
    # Common patterns for humanoid robots
    arm_keywords = ['shoulder', 'elbow', 'wrist']
    leg_keywords = ['hip', 'knee', 'ankle']
    
    def is_left(name):
        """Check if name indicates left side."""
        name_lower = name.lower()
        return name_lower.startswith('left_') or '_l_' in name_lower
    
    def is_right(name):
        """Check if name indicates right side."""
        name_lower = name.lower()
        return name_lower.startswith('right_') or '_r_' in name_lower
    
    arms = {'left': [], 'right': []}
    legs = {'left': [], 'right': []}
    
    # Identify arms
    for link_name in links.keys():
        link_lower = link_name.lower()
        is_arm = any(kw in link_lower for kw in arm_keywords)
        is_leg = any(kw in link_lower for kw in leg_keywords)
        
        if is_arm and not is_leg:
            if is_left(link_name):
                arms['left'].append(link_name)
            elif is_right(link_name):
                arms['right'].append(link_name)
        
        if is_leg:
            if is_left(link_name):
                legs['left'].append(link_name)
            elif is_right(link_name):
                legs['right'].append(link_name)
    
    # Identify arm joints
    arm_joints = {'left': [], 'right': []}
    leg_joints = {'left': [], 'right': []}
    
    for joint_name, joint_info in joints.items():
        joint_lower = joint_name.lower()
        is_arm = any(kw in joint_lower for kw in arm_keywords)
        is_leg = any(kw in joint_lower for kw in leg_keywords)
        
        if is_arm and not is_leg:
            if is_left(joint_name):
                arm_joints['left'].append(joint_name)
            elif is_right(joint_name):
                arm_joints['right'].append(joint_name)
        
        if is_leg:
            if is_left(joint_name):
                leg_joints['left'].append(joint_name)
            elif is_right(joint_name):
                leg_joints['right'].append(joint_name)
    
    return arms, arm_joints, legs, leg_joints


def identify_hands(urdf_data):
    """Identify hand links and joints (3-finger dexterous hand)."""
    links = urdf_data['links']
    joints = urdf_data['joints']
    
    hand_keywords = ['hand', 'thumb', 'index', 'middle']
    
    def is_left(name):
        name_lower = name.lower()
        return name_lower.startswith('left_hand') or (name_lower.startswith('left_') and any(kw in name_lower for kw in ['thumb', 'index', 'middle']))
    
    def is_right(name):
        name_lower = name.lower()
        return name_lower.startswith('right_hand') or (name_lower.startswith('right_') and any(kw in name_lower for kw in ['thumb', 'index', 'middle']))
    
    hand_links = {'left': [], 'right': []}
    hand_joints = {'left': [], 'right': []}
    finger_links = {'left': {'thumb': [], 'index': [], 'middle': []}, 
                    'right': {'thumb': [], 'index': [], 'middle': []}}
    finger_joints = {'left': {'thumb': [], 'index': [], 'middle': []}, 
                     'right': {'thumb': [], 'index': [], 'middle': []}}
    
    # Identify hand links
    for link_name in links.keys():
        link_lower = link_name.lower()
        is_hand = any(kw in link_lower for kw in hand_keywords)
        
        if is_hand:
            if is_left(link_name):
                hand_links['left'].append(link_name)
                # Categorize by finger type
                if 'thumb' in link_lower:
                    finger_links['left']['thumb'].append(link_name)
                elif 'index' in link_lower:
                    finger_links['left']['index'].append(link_name)
                elif 'middle' in link_lower:
                    finger_links['left']['middle'].append(link_name)
            elif is_right(link_name):
                hand_links['right'].append(link_name)
                # Categorize by finger type
                if 'thumb' in link_lower:
                    finger_links['right']['thumb'].append(link_name)
                elif 'index' in link_lower:
                    finger_links['right']['index'].append(link_name)
                elif 'middle' in link_lower:
                    finger_links['right']['middle'].append(link_name)
    
    # Identify hand joints
    for joint_name in joints.keys():
        joint_lower = joint_name.lower()
        is_hand = any(kw in joint_lower for kw in hand_keywords)
        
        if is_hand:
            if is_left(joint_name):
                hand_joints['left'].append(joint_name)
                # Categorize by finger type
                if 'thumb' in joint_lower:
                    finger_joints['left']['thumb'].append(joint_name)
                elif 'index' in joint_lower:
                    finger_joints['left']['index'].append(joint_name)
                elif 'middle' in joint_lower:
                    finger_joints['left']['middle'].append(joint_name)
            elif is_right(joint_name):
                hand_joints['right'].append(joint_name)
                # Categorize by finger type
                if 'thumb' in joint_lower:
                    finger_joints['right']['thumb'].append(joint_name)
                elif 'index' in joint_lower:
                    finger_joints['right']['index'].append(joint_name)
                elif 'middle' in joint_lower:
                    finger_joints['right']['middle'].append(joint_name)
    
    return hand_links, hand_joints, finger_links, finger_joints


def find_eef_links(urdf_data):
    """Find end-effector links (typically hand palm links)."""
    links = urdf_data['links']
    
    eef_links = {'left': None, 'right': None}
    
    # Look for hand palm links
    for link_name in links.keys():
        link_lower = link_name.lower()
        if 'hand_palm' in link_lower or 'palm' in link_lower:
            if link_lower.startswith('left_'):
                eef_links['left'] = link_name
            elif link_lower.startswith('right_'):
                eef_links['right'] = link_name
    
    return eef_links


def find_base_links(urdf_data):
    """Find base/torso links."""
    links = urdf_data['links']
    
    base_keywords = ['pelvis', 'torso', 'base', 'waist']
    base_links = []
    
    for link_name in links.keys():
        link_lower = link_name.lower()
        if any(kw in link_lower for kw in base_keywords):
            base_links.append(link_name)
    
    return base_links


def generate_python_code(urdf_data, arms, arm_joints, legs, leg_joints, 
                        hand_links, hand_joints, finger_links, finger_joints,
                        eef_links, base_links):
    """Generate Python code suggestions for the robot class."""
    
    print("\n" + "="*80)
    print("PYTHON CODE SUGGESTIONS FOR ROBOT CLASS")
    print("="*80)
    
    print("\n# Arm link names:")
    print("@cached_property")
    print("def arm_link_names(self):")
    print("    return {")
    print(f"        'left': {arms['left']},")
    print(f"        'right': {arms['right']},")
    print("    }")
    
    print("\n# Arm joint names:")
    print("@cached_property")
    print("def arm_joint_names(self):")
    print("    return {")
    print(f"        'left': {arm_joints['left']},")
    print(f"        'right': {arm_joints['right']},")
    print("    }")
    
    print("\n# Leg link names:")
    print("@cached_property")
    print("def leg_link_names(self):")
    print("    return {")
    print(f"        'left': {legs['left']},")
    print(f"        'right': {legs['right']},")
    print("    }")
    
    print("\n# Leg joint names:")
    print("@cached_property")
    print("def leg_joint_names(self):")
    print("    return {")
    print(f"        'left': {leg_joints['left']},")
    print(f"        'right': {leg_joints['right']},")
    print("    }")
    
    print("\n# End-effector link names:")
    print("@cached_property")
    print("def eef_link_names(self):")
    print("    return {")
    print(f"        'left': '{eef_links['left']}',")
    print(f"        'right': '{eef_links['right']}',")
    print("    }")
    
    print("\n# Hand link names (3-finger dexterous hand):")
    print("@cached_property")
    print("def hand_link_names(self):")
    print("    return {")
    print("        'left': {")
    print(f"            'palm': '{[l for l in hand_links['left'] if 'palm' in l.lower()][0] if any('palm' in l.lower() for l in hand_links['left']) else 'left_hand_palm_link'}',")
    print(f"            'thumb': {finger_links['left']['thumb']},")
    print(f"            'index': {finger_links['left']['index']},")
    print(f"            'middle': {finger_links['left']['middle']},")
    print("        },")
    print("        'right': {")
    print(f"            'palm': '{[l for l in hand_links['right'] if 'palm' in l.lower()][0] if any('palm' in l.lower() for l in hand_links['right']) else 'right_hand_palm_link'}',")
    print(f"            'thumb': {finger_links['right']['thumb']},")
    print(f"            'index': {finger_links['right']['index']},")
    print(f"            'middle': {finger_links['right']['middle']},")
    print("        },")
    print("    }")
    
    print("\n# Hand joint names (3-finger dexterous hand):")
    print("@cached_property")
    print("def hand_joint_names(self):")
    print("    return {")
    print("        'left': {")
    print(f"            'thumb': {finger_joints['left']['thumb']},")
    print(f"            'index': {finger_joints['left']['index']},")
    print(f"            'middle': {finger_joints['left']['middle']},")
    print("        },")
    print("        'right': {")
    print(f"            'thumb': {finger_joints['right']['thumb']},")
    print(f"            'index': {finger_joints['right']['index']},")
    print(f"            'middle': {finger_joints['right']['middle']},")
    print("        },")
    print("    }")
    
    print("\n# Base link names:")
    print("@cached_property")
    print("def base_link_names(self):")
    print(f"    return {base_links}")


def main():
    # Default URDF path
    default_urdf = "/mnt/nas26/qiang.liu/unitree_ros/robots/g1_description/g1_29dof_with_hand.urdf"
    
    # Check environment variable for dataset path
    if "OMNIGIBSON_DATA_PATH" in os.environ:
        dataset_path = os.environ["OMNIGIBSON_DATA_PATH"]
        alt_urdf = f"{dataset_path}/omnigibson-robot-assets/models/unitree_g1/urdf/g1_29dof_with_hand.urdf"
    else:
        alt_urdf = "/mnt/nas26/wenxin.shao/workspace/RLinf/dataset/BEHAVIOR-1K-datasets/omnigibson-robot-assets/models/unitree_g1/urdf/g1_29dof_with_hand.urdf"
    
    # Determine URDF path
    if len(sys.argv) > 1:
        urdf_path = sys.argv[1]
    elif os.path.exists(default_urdf):
        urdf_path = default_urdf
    elif os.path.exists(alt_urdf):
        urdf_path = alt_urdf
    else:
        print("ERROR: URDF file not found.")
        print(f"Please provide the path: python {sys.argv[0]} <path_to_urdf>")
        print(f"Or ensure the file exists at: {default_urdf}")
        sys.exit(1)
    
    print("="*80)
    print("Unitree G1 URDF Structure Examination")
    print("="*80)
    print(f"\nURDF file: {urdf_path}\n")
    
    # Parse URDF
    urdf_data = parse_urdf(urdf_path)
    if urdf_data is None:
        sys.exit(1)
    
    print(f"Total links: {len(urdf_data['links'])}")
    print(f"Total joints: {len(urdf_data['joints'])}")
    print(f"Root links: {urdf_data['root_links']}")
    
    # Identify structures
    arms, arm_joints, legs, leg_joints = identify_arms_legs(urdf_data)
    hand_links, hand_joints, finger_links, finger_joints = identify_hands(urdf_data)
    eef_links = find_eef_links(urdf_data)
    base_links = find_base_links(urdf_data)
    
    # Print results
    print("\n" + "="*80)
    print("STRUCTURE ANALYSIS")
    print("="*80)
    
    print("\nBase/Torso Links:")
    for link in base_links:
        print(f"  - {link}")
    
    print("\nLeft Arm Links:")
    for link in sorted(arms['left']):
        print(f"  - {link}")
    
    print("\nRight Arm Links:")
    for link in sorted(arms['right']):
        print(f"  - {link}")
    
    print("\nLeft Arm Joints:")
    for joint in sorted(arm_joints['left']):
        print(f"  - {joint}")
    
    print("\nRight Arm Joints:")
    for joint in sorted(arm_joints['right']):
        print(f"  - {joint}")
    
    print("\nLeft Leg Links:")
    for link in sorted(legs['left']):
        print(f"  - {link}")
    
    print("\nRight Leg Links:")
    for link in sorted(legs['right']):
        print(f"  - {link}")
    
    print("\nLeft Leg Joints:")
    for joint in sorted(leg_joints['left']):
        print(f"  - {joint}")
    
    print("\nRight Leg Joints:")
    for joint in sorted(leg_joints['right']):
        print(f"  - {joint}")
    
    print("\nLeft Hand Links (3-finger dexterous hand):")
    print(f"  Palm: {eef_links['left']}")
    print(f"  Thumb: {finger_links['left']['thumb']}")
    print(f"  Index: {finger_links['left']['index']}")
    print(f"  Middle: {finger_links['left']['middle']}")
    
    print("\nRight Hand Links (3-finger dexterous hand):")
    print(f"  Palm: {eef_links['right']}")
    print(f"  Thumb: {finger_links['right']['thumb']}")
    print(f"  Index: {finger_links['right']['index']}")
    print(f"  Middle: {finger_links['right']['middle']}")
    
    print("\nLeft Hand Joints:")
    print(f"  Thumb: {finger_joints['left']['thumb']}")
    print(f"  Index: {finger_joints['left']['index']}")
    print(f"  Middle: {finger_joints['left']['middle']}")
    
    print("\nRight Hand Joints:")
    print(f"  Thumb: {finger_joints['right']['thumb']}")
    print(f"  Index: {finger_joints['right']['index']}")
    print(f"  Middle: {finger_joints['right']['middle']}")
    
    # Generate Python code
    generate_python_code(urdf_data, arms, arm_joints, legs, leg_joints,
                        hand_links, hand_joints, finger_links, finger_joints,
                        eef_links, base_links)
    
    print("\n" + "="*80)
    print("Examination complete!")
    print("="*80)


if __name__ == "__main__":
    main()
