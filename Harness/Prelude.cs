// Определения, которые LeetCode дает "из коробки" для задач на C#.
// Этот файл подключается к коду задач раздела "Задачи".
global using System.Text;

/// <summary>Узел односвязного списка (как на LeetCode).</summary>
public class ListNode
{
    public int val;
    public ListNode next;

    public ListNode(int val = 0, ListNode next = null)
    {
        this.val = val;
        this.next = next;
    }
}

/// <summary>Узел двоичного дерева (как на LeetCode).</summary>
public class TreeNode
{
    public int val;
    public TreeNode left;
    public TreeNode right;

    public TreeNode(int val = 0, TreeNode left = null, TreeNode right = null)
    {
        this.val = val;
        this.left = left;
        this.right = right;
    }
}
